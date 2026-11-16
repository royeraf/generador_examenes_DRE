/**
 * Composable de tiempo real para vistas.
 *
 *   const { conectado, suscribirAsignacion } = useRealtime()
 *   const dejar = suscribirAsignacion(id, (evento) => { ... })
 *
 * Las suscripciones se cancelan solas al desmontar el componente.
 */
import { onUnmounted, ref } from 'vue'
import { realtime, type ManejadorEvento } from '../services/realtime'

export function useRealtime() {
  const conectado = ref(realtime.conectado)
  const limpiadores = new Set<() => void>()

  const dejarDeObservar = realtime.observarEstado((valor) => {
    conectado.value = valor
  })

  function suscribirAsignacion(asignacionId: number, manejador: ManejadorEvento): () => void {
    const cancelar = realtime.suscribirAsignacion(asignacionId, manejador)
    const limpiar = () => {
      cancelar()
      limpiadores.delete(limpiar)
    }
    limpiadores.add(limpiar)
    return limpiar
  }

  onUnmounted(() => {
    dejarDeObservar()
    for (const limpiar of [...limpiadores]) limpiar()
    limpiadores.clear()
  })

  return { conectado, suscribirAsignacion }
}
