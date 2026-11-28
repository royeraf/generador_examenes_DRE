/**
 * Cliente del canal de tiempo real (WebSocket).
 *
 * Una sola conexión por pestaña. Los componentes se suscriben a canales y el
 * socket se abre cuando hay al menos un oyente y se cierra cuando no queda
 * ninguno.
 *
 * Puntos delicados (ver docs/TIEMPO_REAL.md):
 * - El ticket de conexión es de vida corta: al reconectar se pide uno nuevo.
 * - La reconexión usa "full jitter" para que un reinicio del backend no haga
 *   reconectar a todo un colegio en el mismo segundo.
 * - Ping de aplicación cada 25 s: detecta NAT/proxies que se comen la conexión
 *   aunque el socket siga "abierto" en el navegador.
 * - Códigos 4401/4403 = sesión revocada o sin permiso: se limpia el token y se
 *   vuelve al login, igual que el interceptor 401 de `api.ts`.
 */
import { API_BASE_URL, realtimeService } from './api'

export interface EventoTiempoReal<T = unknown> {
  v: number
  t: 'hello' | 'event' | 'pong' | 'subscribed' | 'error'
  id?: number
  canal?: string
  tipo?: string
  data?: T
  canales?: string[]
  pid?: number
  now?: string
  code?: string
}

export type ManejadorEvento = (evento: EventoTiempoReal) => void

const PING_MS = 25_000
const PONG_TIMEOUT_MS = 10_000
const RECONEXION_MAX_MS = 30_000

function urlSocket(ticket: string): string {
  const configurada = (import.meta.env.VITE_WS_URL as string | undefined) ?? API_BASE_URL
  let base: string

  if (/^wss?:\/\//i.test(configurada)) {
    base = configurada
  } else if (/^https?:\/\//i.test(configurada)) {
    base = configurada.replace(/^http/i, 'ws')
  } else {
    // En producción API_BASE_URL es relativo ('/api'). El constructor de
    // WebSocket exige una URL absoluta, así que se resuelve contra el origen
    // de la página (funciona igual en http://localhost y en el dominio HTTPS).
    const protocolo = window.location.protocol === 'https:' ? 'wss:' : 'ws:'
    const ruta = configurada.startsWith('/') ? configurada : `/${configurada}`
    base = `${protocolo}//${window.location.host}${ruta}`
  }

  base = base.replace(/\/+$/, '')
  // API_BASE_URL termina en /api; el endpoint del socket cuelga de ahí.
  const ruta = base.endsWith('/api') ? `${base}/realtime/ws` : `${base}/api/realtime/ws`
  return `${ruta}?ticket=${encodeURIComponent(ticket)}`
}

function cerrarSesionLocal(): void {
  localStorage.removeItem('token')
  document.cookie = '_logged_in_=; expires=Thu, 01 Jan 1970 00:00:00 UTC; path=/'
  const ruta = window.location.pathname
  if (ruta !== '/login' && ruta !== '/registro') {
    window.location.assign('/login')
  }
}

class ClienteTiempoReal {
  private ws: WebSocket | null = null
  private oyentes = new Map<string, Set<ManejadorEvento>>()
  private canalesSocket = new Set<string>()
  private canalesRechazados = new Set<string>()
  private intentoSuscribir = new Set<string>()
  private estadoOyentes = new Set<(conectado: boolean) => void>()
  private intentos = 0
  private timerReconexion: number | null = null
  private timerPing: number | null = null
  private ultimoLatido = 0
  private abriendo = false
  private cerradoManual = false
  private escuchasGlobales = false

  /** True cuando el socket está abierto y autenticado. */
  get conectado(): boolean {
    return this.ws !== null && this.ws.readyState === WebSocket.OPEN
  }

  observarEstado(oyente: (conectado: boolean) => void): () => void {
    this.estadoOyentes.add(oyente)
    oyente(this.conectado)
    return () => this.estadoOyentes.delete(oyente)
  }

  suscribirAsignacion(asignacionId: number, manejador: ManejadorEvento): () => void {
    return this.suscribir(`asignacion:${asignacionId}`, manejador)
  }

  private suscribir(canal: string, manejador: ManejadorEvento): () => void {
    const existentes = this.oyentes.get(canal)
    if (existentes) existentes.add(manejador)
    else this.oyentes.set(canal, new Set([manejador]))

    this.registrarEscuchasGlobales()
    void this.asegurarConexion()

    return () => this.desuscribir(canal, manejador)
  }

  private desuscribir(canal: string, manejador: ManejadorEvento): void {
    const oyentes = this.oyentes.get(canal)
    if (!oyentes) return
    oyentes.delete(manejador)
    if (oyentes.size > 0) return

    this.oyentes.delete(canal)
    if (this.canalesSocket.has(canal)) {
      this.canalesSocket.delete(canal)
      this.enviar({ t: 'unsubscribe', canal })
    }
    if (this.oyentes.size === 0) this.cerrar()
  }

  // ── conexión ─────────────────────────────────────────────────────────────
  private async asegurarConexion(): Promise<void> {
    if (this.oyentes.size === 0 || this.abriendo) return
    this.abriendo = true
    this.cerradoManual = false
    try {
      const faltantes = [...this.oyentes.keys()].filter(
        (canal) => !this.canalesSocket.has(canal) && !this.canalesRechazados.has(canal),
      )

      if (this.ws && this.ws.readyState === WebSocket.OPEN) {
        if (faltantes.length > 0) await this.suscribirCanales()
        return
      }
      if (this.ws && this.ws.readyState === WebSocket.CONNECTING) return

      const ticket = await realtimeService.getTicket(this.idsAsignacion())
      this.abrirSocket(ticket.ticket)
    } catch {
      // Sin ticket (red caída, backend reiniciando): reintentar con backoff.
      this.programarReconexion()
    } finally {
      this.abriendo = false
    }
  }

  private async suscribirCanales(): Promise<void> {
    try {
      // El ticket nuevo incluye todos los canales autorizados para los ids
      // abiertos en esta pestaña; el servidor agrega solo los que faltan.
      const ticket = await realtimeService.getTicket(this.idsAsignacion())
      this.intentoSuscribir = new Set(this.oyentes.keys())
      this.enviar({ t: 'subscribe', ticket: ticket.ticket })
    } catch {
      // Se reintenta en la próxima suscripción o al reconectar.
    }
  }

  /**
   * El servidor es la fuente de verdad de los canales. Si falta algún canal que
   * no se llegó a pedir (porque se suscribió mientras el socket conectaba), se
   * pide ahora; si ya se pidió y no llegó, no está autorizado y no se reintenta
   * (evitaría un bucle de tickets contra el backend).
   */
  private sincronizarCanales(canales: string[]): void {
    this.canalesSocket = new Set(canales)
    const faltan = [...this.oyentes.keys()].filter((canal) => !this.canalesSocket.has(canal))
    if (faltan.length === 0) {
      this.canalesRechazados.clear()
      return
    }
    const pendientes = faltan.filter((canal) => !this.intentoSuscribir.has(canal))
    if (pendientes.length > 0) {
      void this.suscribirCanales()
      return
    }
    this.canalesRechazados = new Set(faltan)
  }

  private idsAsignacion(): number[] {
    return [...this.oyentes.keys()]
      .filter((canal) => canal.startsWith('asignacion:'))
      .map((canal) => Number(canal.split(':')[1]))
      .filter((id) => Number.isFinite(id))
  }

  private abrirSocket(ticket: string): void {
    const ws = new WebSocket(urlSocket(ticket), 'sieva.v1')
    this.ws = ws

    ws.onopen = () => {
      this.intentos = 0
      this.canalesRechazados.clear()
      this.intentoSuscribir.clear()
      this.canalesSocket = new Set(this.oyentes.keys())
      this.iniciarPing()
      this.notificarEstado(true)
    }

    ws.onmessage = (evento: MessageEvent<string>) => this.recibir(evento.data)

    ws.onclose = (evento: CloseEvent) => this.manejarCierre(evento)

    ws.onerror = () => {
      // `onclose` se dispara siempre después; no hay nada más que hacer aquí.
    }
  }

  private recibir(raw: string): void {
    let mensaje: EventoTiempoReal
    try {
      mensaje = JSON.parse(raw) as EventoTiempoReal
    } catch {
      return
    }

    this.ultimoLatido = Date.now()

    if (mensaje.t === 'hello' || mensaje.t === 'subscribed') {
      this.sincronizarCanales(mensaje.canales ?? [])
      return
    }

    if (mensaje.t !== 'event' || !mensaje.canal) return

    // Se copia el set para poder desuscribir durante la iteración.
    const oyentes = this.oyentes.get(mensaje.canal)
    if (!oyentes) return
    for (const oyente of [...oyentes]) {
      try {
        oyente(mensaje)
      } catch (error) {
        console.error('[tiempo real] error en un oyente', error)
      }
    }
  }

  private enviar(mensaje: Record<string, unknown>): void {
    if (!this.ws || this.ws.readyState !== WebSocket.OPEN) return
    try {
      this.ws.send(JSON.stringify(mensaje))
    } catch {
      // El socket se cayó entre la comprobación y el envío.
    }
  }

  private manejarCierre(evento: CloseEvent): void {
    this.detenerPing()
    this.ws = null
    this.canalesSocket.clear()
    this.canalesRechazados.clear()
    this.intentoSuscribir.clear()
    this.notificarEstado(false)

    if (this.cerradoManual) return

    // Sesión cerrada/revocada o sin permisos: no tiene sentido reconectar.
    if (evento.code === 4401 || evento.code === 4403) {
      this.cerrar()
      cerrarSesionLocal()
      return
    }

    this.programarReconexion()
  }

  private programarReconexion(): void {
    if (this.timerReconexion !== null || this.oyentes.size === 0) return
    this.intentos += 1
    // Full jitter: reparte las reconexiones de todo un aula en el tiempo.
    const techo = Math.min(RECONEXION_MAX_MS, 1000 * 2 ** Math.min(this.intentos, 5))
    const espera = Math.round(Math.random() * techo)
    this.timerReconexion = window.setTimeout(() => {
      this.timerReconexion = null
      void this.asegurarConexion()
    }, espera)
  }

  private cerrar(): void {
    this.cerradoManual = true
    if (this.timerReconexion !== null) {
      window.clearTimeout(this.timerReconexion)
      this.timerReconexion = null
    }
    this.detenerPing()
    const ws = this.ws
    this.ws = null
    this.canalesSocket.clear()
    this.notificarEstado(false)
    if (ws) {
      try {
        ws.close(1000, 'sin suscriptores')
      } catch {
        // ya estaba cerrado
      }
    }
  }

  // ── latido ───────────────────────────────────────────────────────────────
  private iniciarPing(): void {
    this.detenerPing()
    this.ultimoLatido = Date.now()
    this.timerPing = window.setInterval(() => {
      if (Date.now() - this.ultimoLatido > PING_MS + PONG_TIMEOUT_MS) {
        // El servidor dejó de responder sin cerrar: forzar reconexión.
        this.ws?.close(4000, 'sin respuesta')
        return
      }
      this.enviar({ t: 'ping' })
    }, PING_MS)
  }

  private detenerPing(): void {
    if (this.timerPing !== null) {
      window.clearInterval(this.timerPing)
      this.timerPing = null
    }
  }

  // ── eventos del navegador ────────────────────────────────────────────────
  private registrarEscuchasGlobales(): void {
    if (this.escuchasGlobales) return
    this.escuchasGlobales = true
    window.addEventListener('online', () => {
      if (this.oyentes.size > 0 && !this.conectado) void this.asegurarConexion()
    })
    document.addEventListener('visibilitychange', () => {
      // Los móviles congelan pestañas: al volver, el socket suele estar muerto.
      if (document.visibilityState === 'visible' && this.oyentes.size > 0 && !this.conectado) {
        void this.asegurarConexion()
      }
    })
  }

  private notificarEstado(conectado: boolean): void {
    for (const oyente of [...this.estadoOyentes]) oyente(conectado)
  }
}

export const realtime = new ClienteTiempoReal()
