<script setup lang="ts">
import { computed, onMounted, onUnmounted, ref, type Component } from 'vue'
import {
  AlertTriangle,
  Bug,
  Building2,
  CalendarDays,
  CheckCircle2,
  ChevronLeft,
  ChevronRight,
  Clock,
  Download,
  FileWarning,
  Filter,
  Inbox,
  KeyRound,
  Lightbulb,
  Loader2,
  MapPin,
  MessageSquare,
  Monitor,
  Paperclip,
  RefreshCw,
  Search,
  Send,
  UserRound,
  X,
} from 'lucide-vue-next'
import Header from '../../shared/components/Header.vue'
import EduBackground from '../../shared/components/EduBackground.vue'
import Footer from '../../shared/components/Footer.vue'
import { reportesService } from '../../shared/services/api'
import { Toast } from '../../shared/utils/swal'
import { formatFileSize } from '../../shared/utils/uploadFeedback'
import { useField, useForm } from 'vee-validate'
import * as yup from 'yup'
import type {
  EstadoReporte,
  Reporte,
  ReporteAdjunto,
  ReporteFiltros,
  ReporteResumen,
  SeveridadReporte,
  TipoReporte,
} from '../../shared/types/reporte'

const cargando = ref(true)
const cargandoLista = ref(false)
const error = ref('')

const resumen = ref<ReporteResumen | null>(null)
const reportes = ref<Reporte[]>([])
const total = ref(0)
const page = ref(1)
const pages = ref(1)

const filtros = ref({
  q: '',
  estado: '' as '' | EstadoReporte,
  tipo: '' as '' | TipoReporte,
  severidad: '' as '' | SeveridadReporte,
  fecha_desde: '',
  fecha_hasta: '',
})

const seleccionado = ref<Reporte | null>(null)
const guardando = ref(false)
const descargandoId = ref<number | null>(null)

// ── Validación con vee-validate + yup ────────────────────────────────────────
const ESTADOS_VALIDOS: EstadoReporte[] = ['pendiente', 'en_revision', 'resuelto', 'descartado']

const atencionSchema = yup.object({
  estado: yup
    .mixed<EstadoReporte>()
    .oneOf(ESTADOS_VALIDOS, 'Selecciona un estado válido')
    .required('Selecciona el estado del reporte'),
  respuesta: yup
    .string()
    .trim()
    .max(3000, 'La respuesta no debe superar los 3000 caracteres')
    .when('estado', {
      is: (estado: EstadoReporte) => estado === 'resuelto' || estado === 'descartado',
      then: (schema) =>
        schema
          .required('Escribe una respuesta para cerrar el reporte')
          .min(5, 'La respuesta debe tener al menos 5 caracteres'),
      otherwise: (schema) => schema.optional(),
    }),
})

const { handleSubmit, resetForm } = useForm({
  validationSchema: atencionSchema,
  initialValues: {
    estado: 'en_revision' as EstadoReporte,
    respuesta: '',
  },
})

const { value: estadoAtencion, errorMessage: estadoError } = useField<EstadoReporte>('estado')
const { value: respuestaAtencion, errorMessage: respuestaError } = useField<string>('respuesta')

const ROL_LABELS: Record<string, string> = {
  especialista_dre_comunicacion: 'Especialista DRE Comunicación',
  especialista_dre_matematica: 'Especialista DRE Matemática',
  responsable_ugel: 'Responsable UGEL',
  director: 'Director',
  auxiliar: 'Auxiliar',
  docente: 'Docente',
  estudiante: 'Estudiante',
}

const tipoLabels: Record<TipoReporte, string> = {
  falla_tecnica: 'Falla técnica',
  problema_examen: 'Problema en examen',
  acceso_cuenta: 'Acceso o cuenta',
  sugerencia: 'Sugerencia',
  otro: 'Otro',
}

const tipoIconos: Record<TipoReporte, Component> = {
  falla_tecnica: Bug,
  problema_examen: FileWarning,
  acceso_cuenta: KeyRound,
  sugerencia: Lightbulb,
  otro: MessageSquare,
}

const estadoConfig: Record<EstadoReporte, { label: string; badge: string; dot: string }> = {
  pendiente: {
    label: 'Pendiente',
    badge: 'bg-amber-50 text-amber-700 border-amber-200 dark:bg-amber-900/30 dark:text-amber-300 dark:border-amber-800/60',
    dot: 'bg-amber-500',
  },
  en_revision: {
    label: 'En revisión',
    badge: 'bg-sky-50 text-sky-700 border-sky-200 dark:bg-sky-900/30 dark:text-sky-300 dark:border-sky-800/60',
    dot: 'bg-sky-500',
  },
  resuelto: {
    label: 'Resuelto',
    badge: 'bg-emerald-50 text-emerald-700 border-emerald-200 dark:bg-emerald-900/30 dark:text-emerald-300 dark:border-emerald-800/60',
    dot: 'bg-emerald-500',
  },
  descartado: {
    label: 'Descartado',
    badge: 'bg-slate-100 text-slate-600 border-slate-200 dark:bg-slate-800 dark:text-slate-300 dark:border-slate-700',
    dot: 'bg-slate-400',
  },
}

const severidadConfig: Record<SeveridadReporte, { label: string; badge: string; bar: string }> = {
  baja: {
    label: 'Impacto bajo',
    badge: 'bg-emerald-50 text-emerald-700 border-emerald-200 dark:bg-emerald-900/30 dark:text-emerald-300 dark:border-emerald-800/60',
    bar: 'bg-emerald-400',
  },
  media: {
    label: 'Impacto medio',
    badge: 'bg-amber-50 text-amber-700 border-amber-200 dark:bg-amber-900/30 dark:text-amber-300 dark:border-amber-800/60',
    bar: 'bg-amber-400',
  },
  alta: {
    label: 'Impacto alto',
    badge: 'bg-rose-50 text-rose-700 border-rose-200 dark:bg-rose-900/30 dark:text-rose-300 dark:border-rose-800/60',
    bar: 'bg-rose-500',
  },
}

const tarjetas = computed(() => [
  {
    key: 'pendiente' as const,
    label: 'Pendientes',
    valor: resumen.value?.pendientes ?? 0,
    icon: AlertTriangle,
    color: 'from-amber-400 to-orange-500',
    ring: 'hover:border-amber-300 dark:hover:border-amber-700',
  },
  {
    key: 'en_revision' as const,
    label: 'En revisión',
    valor: resumen.value?.en_revision ?? 0,
    icon: Clock,
    color: 'from-sky-400 to-blue-500',
    ring: 'hover:border-sky-300 dark:hover:border-sky-700',
  },
  {
    key: 'resuelto' as const,
    label: 'Resueltos',
    valor: resumen.value?.resueltos ?? 0,
    icon: CheckCircle2,
    color: 'from-emerald-400 to-teal-500',
    ring: 'hover:border-emerald-300 dark:hover:border-emerald-700',
  },
  {
    key: 'total' as const,
    label: 'Últimas 24 h',
    valor: resumen.value?.ultimas_24h ?? 0,
    icon: Inbox,
    color: 'from-indigo-400 to-purple-500',
    ring: 'hover:border-indigo-300 dark:hover:border-indigo-700',
  },
])

const hayFiltros = computed(() =>
  Boolean(
    filtros.value.q.trim() ||
    filtros.value.estado ||
    filtros.value.tipo ||
    filtros.value.severidad ||
    filtros.value.fecha_desde ||
    filtros.value.fecha_hasta
  )
)

function mensajeError(e: unknown): string {
  const detalle = (e as { response?: { data?: { detail?: unknown } } })?.response?.data?.detail
  if (typeof detalle === 'string') return detalle
  return 'No se pudo conectar con el servidor. Inténtalo otra vez.'
}

function rolLabel(codigo: string | null): string {
  if (!codigo) return 'Sin rol'
  return ROL_LABELS[codigo] ?? codigo
}

function formatFecha(iso: string | null): string {
  if (!iso) return '—'
  const fecha = new Date(iso)
  if (Number.isNaN(fecha.getTime())) return '—'
  return fecha.toLocaleString('es-PE', {
    timeZone: 'America/Lima',
    day: '2-digit',
    month: 'short',
    year: 'numeric',
    hour: '2-digit',
    minute: '2-digit',
  })
}

function ticket(id: number): string {
  return `REP-${String(id).padStart(5, '0')}`
}

function claseCampo(conError: string | undefined): string {
  return conError
    ? 'border-rose-400 focus:border-rose-500 focus:ring-rose-500/40 dark:border-rose-500 dark:focus:border-rose-500'
    : 'border-slate-300 dark:border-slate-700 focus:border-amber-400 dark:focus:border-amber-500 focus:ring-amber-500/50'
}

function tamanoLegible(bytes: number): string {
  return formatFileSize(bytes / 1024)
}

async function descargarAdjunto(adjunto: ReporteAdjunto) {
  descargandoId.value = adjunto.id
  try {
    const blob = await reportesService.descargarAdjunto(adjunto.id)
    const url = URL.createObjectURL(blob)
    const enlace = document.createElement('a')
    enlace.href = url
    enlace.download = adjunto.nombre_original
    enlace.rel = 'noopener'
    document.body.appendChild(enlace)
    enlace.click()
    enlace.remove()
    window.setTimeout(() => URL.revokeObjectURL(url), 30000)
  } catch {
    Toast.fire({ icon: 'error', title: 'No se pudo descargar el adjunto' })
  } finally {
    descargandoId.value = null
  }
}

function iniciales(reporte: Reporte): string {
  const nombre = reporte.reportante_nombre || reporte.reportante_identificador || '?'
  return nombre
    .split(' ')
    .filter(Boolean)
    .slice(0, 2)
    .map((parte) => parte[0]?.toUpperCase())
    .join('')
}

async function cargarResumen() {
  try {
    resumen.value = await reportesService.resumen()
  } catch (e) {
    error.value = mensajeError(e)
  }
}

async function cargarLista(pagina = 1) {
  cargandoLista.value = true
  error.value = ''
  try {
    const params: ReporteFiltros = { page: pagina, size: 15 }
    if (filtros.value.q.trim()) params.q = filtros.value.q.trim()
    if (filtros.value.estado) params.estado = filtros.value.estado
    if (filtros.value.tipo) params.tipo = filtros.value.tipo
    if (filtros.value.severidad) params.severidad = filtros.value.severidad
    if (filtros.value.fecha_desde) params.fecha_desde = filtros.value.fecha_desde
    if (filtros.value.fecha_hasta) params.fecha_hasta = filtros.value.fecha_hasta

    const data = await reportesService.listar(params)
    reportes.value = data.items
    total.value = data.total
    page.value = data.page
    pages.value = data.pages
  } catch (e) {
    error.value = mensajeError(e)
  } finally {
    cargandoLista.value = false
  }
}

async function recargar() {
  cargando.value = true
  await Promise.all([cargarResumen(), cargarLista(page.value)])
  cargando.value = false
}

function filtrar() {
  cargarLista(1)
}

function filtrarPorEstado(estado: EstadoReporte) {
  filtros.value.estado = filtros.value.estado === estado ? '' : estado
  cargarLista(1)
}

function limpiarFiltros() {
  filtros.value = {
    q: '',
    estado: '',
    tipo: '',
    severidad: '',
    fecha_desde: '',
    fecha_hasta: '',
  }
  cargarLista(1)
}

function abrirAtencion(reporte: Reporte) {
  seleccionado.value = reporte
  resetForm({
    values: {
      estado: reporte.estado === 'pendiente' ? 'en_revision' : reporte.estado,
      respuesta: reporte.respuesta ?? '',
    },
  })
  document.body.style.overflow = 'hidden'
}

function cerrarAtencion() {
  seleccionado.value = null
  document.body.style.overflow = ''
}

const guardarAtencion = handleSubmit(async (values) => {
  if (!seleccionado.value) return
  guardando.value = true
  try {
    await reportesService.atender(seleccionado.value.id, {
      estado: values.estado as EstadoReporte,
      respuesta: values.respuesta?.trim() || null,
    })
    Toast.fire({ icon: 'success', title: 'Reporte actualizado' })
    cerrarAtencion()
    await Promise.all([cargarResumen(), cargarLista(page.value)])
  } catch (e) {
    Toast.fire({ icon: 'error', title: mensajeError(e) })
  } finally {
    guardando.value = false
  }
})

function onEscape(event: KeyboardEvent) {
  if (event.key === 'Escape' && seleccionado.value) cerrarAtencion()
}

onMounted(async () => {
  window.addEventListener('keydown', onEscape)
  cargando.value = true
  await Promise.all([cargarResumen(), cargarLista(1)])
  cargando.value = false
})

onUnmounted(() => {
  window.removeEventListener('keydown', onEscape)
  document.body.style.overflow = ''
})
</script>

<template>
  <div class="min-h-screen flex flex-col bg-slate-50 dark:bg-slate-950 transition-colors duration-300">
    <EduBackground variant="amber" />
    <Header
      title="Reportes e incidentes"
      subtitle="Casos enviados por estudiantes, docentes y equipos directivos"
      :show-home="true"
    />

    <main class="relative z-10 flex-1 w-full max-w-6xl mx-auto px-3 sm:px-6 py-4 sm:py-8">
      <!-- Encabezado -->
      <div class="flex flex-col sm:flex-row sm:items-center justify-between gap-3 sm:gap-4 mb-5 sm:mb-6">
        <div class="flex items-center gap-2.5 sm:gap-3">
          <div class="w-10 h-10 sm:w-11 sm:h-11 rounded-xl bg-gradient-to-br from-amber-400 to-orange-500 flex items-center justify-center shadow-lg shadow-orange-500/20 shrink-0">
            <Inbox class="w-4 h-4 sm:w-5 sm:h-5 text-white" />
          </div>
          <div>
            <h1 class="text-base sm:text-xl font-bold text-slate-900 dark:text-white leading-tight">
              Bandeja de atención
            </h1>
            <p class="text-[10px] sm:text-xs text-slate-500 dark:text-slate-400 leading-snug">
              Revisa cada caso, deja una respuesta y cambia su estado.
            </p>
          </div>
        </div>
        <button
          type="button"
          class="w-full sm:w-auto inline-flex items-center justify-center gap-2 rounded-xl border border-slate-200 dark:border-slate-700 bg-white dark:bg-slate-900 px-3.5 py-2.5 text-xs font-bold text-slate-600 dark:text-slate-300 hover:bg-slate-50 dark:hover:bg-slate-800 transition-colors cursor-pointer"
          :disabled="cargando"
          @click="recargar"
        >
          <RefreshCw class="w-4 h-4" :class="cargando ? 'animate-spin' : ''" />
          Actualizar
        </button>
      </div>

      <!-- Tarjetas resumen -->
      <div class="grid grid-cols-2 lg:grid-cols-4 gap-2.5 sm:gap-3 mb-4 sm:mb-5">
        <button
          v-for="tarjeta in tarjetas"
          :key="tarjeta.key"
          type="button"
          class="group relative overflow-hidden rounded-2xl bg-white dark:bg-slate-900 border border-slate-300 dark:border-slate-800 p-3 sm:p-4 text-left shadow-sm transition-all hover:shadow-md hover:-translate-y-0.5 cursor-pointer"
          :class="tarjeta.ring"
          @click="tarjeta.key === 'total' ? recargar() : filtrarPorEstado(tarjeta.key)"
        >
          <div class="flex items-start justify-between gap-2">
            <div class="w-8 h-8 sm:w-9 sm:h-9 rounded-lg bg-gradient-to-br flex items-center justify-center shadow-sm" :class="tarjeta.color">
              <component :is="tarjeta.icon" class="w-3.5 h-3.5 sm:w-4 sm:h-4 text-white" />
            </div>
            <span
              v-if="tarjeta.key !== 'total' && filtros.estado === tarjeta.key"
              class="text-[8px] sm:text-[9px] font-black uppercase tracking-wide text-slate-400 dark:text-slate-500 text-right"
            >Filtrando</span>
          </div>
          <p class="mt-2.5 sm:mt-3 text-xl sm:text-2xl font-black text-slate-900 dark:text-white tabular-nums leading-none">
            {{ tarjeta.valor }}
          </p>
          <p class="mt-1 text-[9px] sm:text-[10px] font-bold uppercase tracking-wide text-slate-400 dark:text-slate-500 leading-tight">
            {{ tarjeta.label }}
          </p>
        </button>
      </div>

      <!-- Filtros -->
      <form
        class="rounded-2xl bg-white dark:bg-slate-900 border border-slate-300 dark:border-slate-800 p-3 sm:p-4 mb-5 shadow-sm"
        @submit.prevent="filtrar"
      >
        <div class="flex flex-col lg:flex-row gap-2.5">
          <div class="relative flex-1 min-w-0">
            <Search class="absolute left-3 top-1/2 -translate-y-1/2 w-4 h-4 text-slate-400 dark:text-slate-500 pointer-events-none" />
            <input
              v-model="filtros.q"
              type="search"
              placeholder="Buscar por asunto, reportante, IE o UGEL…"
              class="w-full rounded-xl border border-slate-300 dark:border-slate-700 bg-white dark:bg-slate-950 pl-9 pr-3 py-2.5 text-[11px] sm:text-xs text-slate-800 dark:text-slate-100 placeholder:text-slate-400 dark:placeholder:text-slate-500 focus:outline-none focus:ring-2 focus:ring-amber-500/50 focus:border-amber-400 transition-colors"
            />
          </div>

          <div class="grid grid-cols-1 min-[420px]:grid-cols-3 lg:flex gap-2 sm:gap-2.5">
            <select
              v-model="filtros.estado"
              aria-label="Filtrar por estado"
              class="w-full min-w-0 rounded-xl border border-slate-300 dark:border-slate-700 bg-white dark:bg-slate-950 px-2.5 py-2.5 text-[11px] sm:text-xs font-semibold text-slate-600 dark:text-slate-300 focus:outline-none focus:ring-2 focus:ring-amber-500/50 focus:border-amber-400"
            >
              <option value="">Estado</option>
              <option value="pendiente">Pendiente</option>
              <option value="en_revision">En revisión</option>
              <option value="resuelto">Resuelto</option>
              <option value="descartado">Descartado</option>
            </select>

            <select
              v-model="filtros.tipo"
              aria-label="Filtrar por tipo"
              class="w-full min-w-0 rounded-xl border border-slate-300 dark:border-slate-700 bg-white dark:bg-slate-950 px-2.5 py-2.5 text-[11px] sm:text-xs font-semibold text-slate-600 dark:text-slate-300 focus:outline-none focus:ring-2 focus:ring-amber-500/50 focus:border-amber-400"
            >
              <option value="">Tipo</option>
              <option value="falla_tecnica">Falla técnica</option>
              <option value="problema_examen">Examen</option>
              <option value="acceso_cuenta">Cuenta</option>
              <option value="sugerencia">Sugerencia</option>
              <option value="otro">Otro</option>
            </select>

            <select
              v-model="filtros.severidad"
              aria-label="Filtrar por impacto"
              class="w-full min-w-0 rounded-xl border border-slate-300 dark:border-slate-700 bg-white dark:bg-slate-950 px-2.5 py-2.5 text-[11px] sm:text-xs font-semibold text-slate-600 dark:text-slate-300 focus:outline-none focus:ring-2 focus:ring-amber-500/50 focus:border-amber-400"
            >
              <option value="">Impacto</option>
              <option value="baja">Bajo</option>
              <option value="media">Medio</option>
              <option value="alta">Alto</option>
            </select>
          </div>

          <div class="grid grid-cols-2 gap-2 sm:gap-2.5">
            <input
              v-model="filtros.fecha_desde"
              type="date"
              aria-label="Desde"
              class="w-full min-w-0 rounded-xl border border-slate-300 dark:border-slate-700 bg-white dark:bg-slate-950 px-2.5 py-2.5 text-[11px] sm:text-xs text-slate-600 dark:text-slate-300 dark:[color-scheme:dark] focus:outline-none focus:ring-2 focus:ring-amber-500/50 focus:border-amber-400"
            />
            <input
              v-model="filtros.fecha_hasta"
              type="date"
              aria-label="Hasta"
              class="w-full min-w-0 rounded-xl border border-slate-300 dark:border-slate-700 bg-white dark:bg-slate-950 px-2.5 py-2.5 text-[11px] sm:text-xs text-slate-600 dark:text-slate-300 dark:[color-scheme:dark] focus:outline-none focus:ring-2 focus:ring-amber-500/50 focus:border-amber-400"
            />
          </div>

          <div class="flex flex-col min-[380px]:flex-row gap-2">
            <button
              type="submit"
              class="w-full min-[380px]:w-auto min-[380px]:flex-1 lg:flex-none inline-flex items-center justify-center gap-1.5 rounded-xl bg-gradient-to-r from-amber-500 to-orange-600 px-4 py-2.5 text-xs font-bold text-white shadow-md shadow-orange-500/20 hover:opacity-95 transition-opacity cursor-pointer"
            >
              <Filter class="w-3.5 h-3.5" />
              Filtrar
            </button>
            <button
              v-if="hayFiltros"
              type="button"
              class="w-full min-[380px]:w-auto inline-flex items-center justify-center gap-1.5 rounded-xl border border-slate-200 dark:border-slate-700 bg-white dark:bg-slate-800 px-3 py-2.5 text-xs font-bold text-slate-500 dark:text-slate-400 hover:bg-slate-50 dark:hover:bg-slate-700 transition-colors cursor-pointer"
              @click="limpiarFiltros"
            >
              <X class="w-3.5 h-3.5" />
              Limpiar
            </button>
          </div>
        </div>
      </form>

      <p v-if="error" class="mb-4 flex items-start gap-2 rounded-xl border border-rose-200 dark:border-rose-800/60 bg-rose-50 dark:bg-rose-900/20 px-3 py-2.5 text-xs font-semibold text-rose-700 dark:text-rose-300">
        <AlertTriangle class="w-4 h-4 shrink-0" />
        {{ error }}
      </p>

      <!-- Resultados -->
      <div class="flex items-center justify-between gap-2 mb-3">
        <p class="text-xs font-bold text-slate-500 dark:text-slate-400">
          {{ total }} {{ total === 1 ? 'reporte' : 'reportes' }}
        </p>
        <p class="text-[11px] text-slate-400 dark:text-slate-500">Página {{ page }} de {{ pages || 1 }}</p>
      </div>

      <div v-if="cargando" class="py-16 flex flex-col items-center justify-center text-slate-400 dark:text-slate-500">
        <Loader2 class="w-7 h-7 animate-spin mb-2" />
        <p class="text-xs">Cargando reportes…</p>
      </div>

      <div
        v-else-if="!reportes.length"
        class="rounded-2xl border-2 border-dashed border-slate-300 dark:border-slate-800 bg-white/60 dark:bg-slate-900/60 py-14 px-6 text-center"
      >
        <div class="w-14 h-14 rounded-2xl bg-slate-100 dark:bg-slate-800 flex items-center justify-center mx-auto mb-3">
          <CheckCircle2 class="w-7 h-7 text-emerald-400" />
        </div>
        <p class="text-sm font-bold text-slate-700 dark:text-slate-200">
          {{ hayFiltros ? 'No hay reportes con esos filtros' : 'No hay reportes por ahora' }}
        </p>
        <p class="text-[11px] text-slate-400 dark:text-slate-500 mt-1">
          {{ hayFiltros ? 'Prueba con otros criterios de búsqueda.' : 'Los nuevos casos aparecerán aquí.' }}
        </p>
      </div>

      <div v-else class="space-y-3">
        <article
          v-for="reporte in reportes"
          :key="reporte.id"
          class="relative overflow-hidden rounded-2xl bg-white dark:bg-slate-900 border border-slate-300 dark:border-slate-800 shadow-sm hover:shadow-md transition-shadow"
        >
          <div class="absolute inset-y-0 left-0 w-1" :class="severidadConfig[reporte.severidad].bar"></div>

          <div class="p-3.5 sm:p-5 pl-4 sm:pl-6">
            <div class="flex items-start justify-between gap-2 sm:gap-3">
              <div class="flex items-start gap-2.5 sm:gap-3 min-w-0">
                <div class="w-9 h-9 sm:w-10 sm:h-10 rounded-xl bg-gradient-to-br from-slate-100 to-slate-200 dark:from-slate-800 dark:to-slate-700 flex items-center justify-center shrink-0 text-[11px] sm:text-xs font-black text-slate-500 dark:text-slate-300">
                  {{ iniciales(reporte) }}
                </div>
                <div class="min-w-0">
                  <div class="flex flex-wrap items-center gap-x-2 gap-y-1">
                    <p class="text-[11px] sm:text-xs font-bold text-slate-800 dark:text-slate-100 truncate max-w-full">
                      {{ reporte.reportante_nombre || 'Usuario sin nombre' }}
                    </p>
                    <span class="text-[8px] sm:text-[9px] font-black uppercase tracking-wide rounded-full bg-slate-100 dark:bg-slate-800 text-slate-500 dark:text-slate-400 px-1.5 py-0.5">
                      {{ rolLabel(reporte.reportante_rol) }}
                    </span>
                  </div>
                  <p class="flex flex-wrap items-center gap-x-2.5 gap-y-0.5 text-[9px] sm:text-[10px] text-slate-400 dark:text-slate-500 mt-1">
                    <span v-if="reporte.reportante_identificador">DNI / Código: {{ reporte.reportante_identificador }}</span>
                    <span v-if="reporte.ie_nombre" class="inline-flex items-center gap-1 min-w-0">
                      <Building2 class="w-3 h-3 shrink-0" /><span class="truncate">{{ reporte.ie_nombre }}</span>
                    </span>
                    <span v-if="reporte.ugel_nombre" class="inline-flex items-center gap-1 min-w-0">
                      <MapPin class="w-3 h-3 shrink-0" /><span class="truncate">{{ reporte.ugel_nombre }}</span>
                    </span>
                  </p>
                </div>
              </div>

              <span
                class="inline-flex items-center gap-1 sm:gap-1.5 rounded-full border px-2 sm:px-2.5 py-0.5 text-[8px] sm:text-[9px] font-black uppercase tracking-wide shrink-0 whitespace-nowrap"
                :class="estadoConfig[reporte.estado].badge"
              >
                <span class="w-1.5 h-1.5 rounded-full" :class="estadoConfig[reporte.estado].dot"></span>
                {{ estadoConfig[reporte.estado].label }}
              </span>
            </div>

            <div class="mt-3">
              <div class="flex flex-wrap items-center gap-1.5 mb-1.5">
                <span class="inline-flex items-center gap-1 text-[9px] font-black uppercase tracking-wide text-slate-500 dark:text-slate-400 bg-slate-100 dark:bg-slate-800 rounded-full px-2 py-0.5">
                  <component :is="tipoIconos[reporte.tipo]" class="w-3 h-3" />
                  {{ tipoLabels[reporte.tipo] }}
                </span>
                <span class="inline-flex items-center text-[9px] font-bold rounded-full border px-2 py-0.5" :class="severidadConfig[reporte.severidad].badge">
                  {{ severidadConfig[reporte.severidad].label }}
                </span>
                <span class="text-[10px] text-slate-400 dark:text-slate-500">· {{ ticket(reporte.id) }}</span>
              </div>
              <h2 class="text-[13px] sm:text-sm font-bold text-slate-800 dark:text-white leading-snug">
                {{ reporte.asunto }}
              </h2>
              <p class="text-[11px] sm:text-xs text-slate-500 dark:text-slate-400 leading-relaxed mt-1 whitespace-pre-line break-words">
                {{ reporte.descripcion }}
              </p>
              <div v-if="reporte.adjuntos?.length" class="mt-2 flex flex-wrap gap-1.5">
                <button
                  v-for="adjunto in reporte.adjuntos"
                  :key="adjunto.id"
                  type="button"
                  :disabled="descargandoId === adjunto.id"
                  class="inline-flex items-center gap-1 rounded-lg border border-slate-200 dark:border-slate-700 bg-slate-50 dark:bg-slate-800/60 px-2 py-1 text-[9px] font-bold text-slate-500 dark:text-slate-400 hover:border-amber-300 hover:text-amber-600 dark:hover:border-amber-700 dark:hover:text-amber-400 disabled:opacity-60 transition-colors cursor-pointer max-w-full sm:max-w-[200px]"
                  :title="adjunto.nombre_original"
                  @click="descargarAdjunto(adjunto)"
                >
                  <Loader2 v-if="descargandoId === adjunto.id" class="w-3 h-3 animate-spin shrink-0" />
                  <Download v-else class="w-3 h-3 shrink-0" />
                  <span class="truncate">{{ adjunto.nombre_original }}</span>
                  <span class="opacity-60 shrink-0 hidden min-[360px]:inline">· {{ tamanoLegible(adjunto.tamano) }}</span>
                </button>
              </div>
            </div>

            <div class="mt-3 flex flex-wrap items-center gap-x-4 gap-y-1.5 text-[9px] sm:text-[10px] text-slate-400 dark:text-slate-500">
              <span class="inline-flex items-center gap-1">
                <CalendarDays class="w-3 h-3" />
                {{ formatFecha(reporte.fecha_creacion) }}
              </span>
              <span v-if="reporte.ruta" class="inline-flex items-center gap-1 min-w-0">
                <Monitor class="w-3 h-3 shrink-0" />
                <span class="truncate max-w-[140px] sm:max-w-[180px]">{{ reporte.ruta }}</span>
              </span>
              <span v-if="reporte.contacto" class="inline-flex items-center gap-1 min-w-0">
                <UserRound class="w-3 h-3 shrink-0" />
                <span class="truncate max-w-[160px] sm:max-w-none">{{ reporte.contacto }}</span>
              </span>
            </div>

            <div
              v-if="reporte.respuesta"
              class="mt-3 rounded-xl border border-emerald-200/70 dark:border-emerald-800/50 bg-emerald-50/70 dark:bg-emerald-900/20 px-3 py-2"
            >
              <p class="text-[9px] font-black uppercase tracking-wide text-emerald-600 dark:text-emerald-400 mb-0.5">
                Respuesta enviada
              </p>
              <p class="text-[11px] text-slate-600 dark:text-slate-300 leading-relaxed">{{ reporte.respuesta }}</p>
              <p v-if="reporte.atendido_por_nombre" class="text-[9px] text-slate-400 dark:text-slate-500 mt-1">
                {{ reporte.atendido_por_nombre }} · {{ formatFecha(reporte.fecha_atencion) }}
              </p>
            </div>

            <div class="mt-3 flex justify-stretch sm:justify-end">
              <button
                type="button"
                class="w-full sm:w-auto inline-flex items-center justify-center gap-1.5 rounded-xl bg-gradient-to-r from-amber-500 to-orange-600 px-3.5 py-2.5 sm:py-2 text-[11px] font-bold text-white shadow-sm shadow-orange-500/20 hover:opacity-95 transition-opacity cursor-pointer"
                @click="abrirAtencion(reporte)"
              >
                <Send class="w-3.5 h-3.5" />
                {{ reporte.estado === 'pendiente' ? 'Atender reporte' : 'Actualizar atención' }}
              </button>
            </div>
          </div>
        </article>
      </div>

      <!-- Paginación -->
      <div v-if="pages > 1" class="flex items-center justify-between gap-2 sm:gap-3 mt-4 sm:mt-5">
        <button
          type="button"
          :disabled="page <= 1 || cargandoLista"
          class="inline-flex items-center gap-1 sm:gap-1.5 rounded-xl border border-slate-200 dark:border-slate-700 bg-white dark:bg-slate-900 px-2.5 sm:px-3 py-2 text-[10px] sm:text-[11px] font-bold text-slate-500 dark:text-slate-400 disabled:opacity-40 disabled:cursor-not-allowed hover:bg-slate-50 dark:hover:bg-slate-800 transition-colors cursor-pointer"
          @click="cargarLista(page - 1)"
        >
          <ChevronLeft class="w-4 h-4" />
          Anterior
        </button>
        <span class="text-[10px] sm:text-[11px] text-slate-400 dark:text-slate-500">{{ page }} / {{ pages }}</span>
        <button
          type="button"
          :disabled="page >= pages || cargandoLista"
          class="inline-flex items-center gap-1 sm:gap-1.5 rounded-xl border border-slate-200 dark:border-slate-700 bg-white dark:bg-slate-900 px-2.5 sm:px-3 py-2 text-[10px] sm:text-[11px] font-bold text-slate-500 dark:text-slate-400 disabled:opacity-40 disabled:cursor-not-allowed hover:bg-slate-50 dark:hover:bg-slate-800 transition-colors cursor-pointer"
          @click="cargarLista(page + 1)"
        >
          Siguiente
          <ChevronRight class="w-4 h-4" />
        </button>
      </div>
    </main>

    <Footer />

    <!-- Modal de atención -->
    <Teleport to="body">
      <Transition
        enter-active-class="transition duration-200 ease-out"
        enter-from-class="opacity-0"
        enter-to-class="opacity-100"
        leave-active-class="transition duration-150 ease-in"
        leave-from-class="opacity-100"
        leave-to-class="opacity-0"
      >
        <div
          v-if="seleccionado"
          class="fixed inset-0 z-[120] bg-slate-900/60 dark:bg-slate-950/80 backdrop-blur-sm"
          @click="cerrarAtencion"
        ></div>
      </Transition>

      <Transition
        enter-active-class="transition duration-250 ease-out transform"
        enter-from-class="translate-y-full sm:translate-y-4 sm:opacity-0"
        enter-to-class="translate-y-0 sm:opacity-100"
        leave-active-class="transition duration-150 ease-in transform"
        leave-from-class="translate-y-0 sm:opacity-100"
        leave-to-class="translate-y-full sm:translate-y-4 sm:opacity-0"
      >
        <div
          v-if="seleccionado"
          class="fixed bottom-0 inset-x-0 sm:inset-0 z-[121] flex sm:items-center sm:justify-center sm:p-6"
          role="dialog"
          aria-modal="true"
          aria-labelledby="atencion-titulo"
        >
          <div class="w-full sm:max-w-lg bg-white dark:bg-slate-900 rounded-t-[2rem] sm:rounded-2xl border-t sm:border border-slate-200 dark:border-slate-800 shadow-2xl flex flex-col max-h-[92dvh] sm:max-h-[85vh] overflow-hidden">
            <div class="py-3 flex justify-center shrink-0 cursor-pointer sm:hidden" @click="cerrarAtencion">
              <div class="w-12 h-1.5 bg-slate-300 dark:bg-slate-700 rounded-full"></div>
            </div>

            <div class="px-4 sm:px-6 pb-3 sm:pb-4 sm:pt-6 border-b border-slate-100 dark:border-slate-800 flex items-start justify-between gap-2.5 sm:gap-3 shrink-0">
              <div class="min-w-0">
                <p class="text-[9px] sm:text-[10px] font-black uppercase tracking-widest text-amber-600 dark:text-amber-400">
                  {{ ticket(seleccionado.id) }} · {{ tipoLabels[seleccionado.tipo] }}
                </p>
                <h3 id="atencion-titulo" class="text-[13px] sm:text-sm font-bold text-slate-900 dark:text-white mt-0.5 leading-snug break-words">
                  {{ seleccionado.asunto }}
                </h3>
              </div>
              <button
                type="button"
                class="w-8 h-8 rounded-full flex items-center justify-center bg-slate-100 hover:bg-slate-200 dark:bg-slate-800 dark:hover:bg-slate-700 text-slate-500 dark:text-slate-400 transition-colors shrink-0 cursor-pointer"
                aria-label="Cerrar"
                @click="cerrarAtencion"
              >
                <X class="w-4 h-4" />
              </button>
            </div>

            <div class="flex-1 overflow-y-auto overscroll-contain px-4 sm:px-6 py-4 space-y-4">
              <div class="rounded-xl border border-slate-200 dark:border-slate-800 bg-slate-50 dark:bg-slate-950/60 p-3">
                <div class="flex flex-wrap items-center gap-x-2 gap-y-1 justify-between">
                  <p class="text-[11px] sm:text-xs font-bold text-slate-800 dark:text-slate-100 break-words">
                    {{ seleccionado.reportante_nombre || 'Usuario sin nombre' }}
                  </p>
                  <span class="text-[8px] sm:text-[9px] font-black uppercase tracking-wide text-slate-500 dark:text-slate-400">
                    {{ rolLabel(seleccionado.reportante_rol) }}
                  </span>
                </div>
                <p class="text-[10px] text-slate-400 dark:text-slate-500 mt-1 break-words">
                  <span v-if="seleccionado.reportante_identificador">DNI / Código: {{ seleccionado.reportante_identificador }} · </span>
                  {{ formatFecha(seleccionado.fecha_creacion) }}
                </p>
                <p v-if="seleccionado.ie_nombre || seleccionado.ugel_nombre" class="text-[10px] text-slate-400 dark:text-slate-500 mt-1 break-words">
                  {{ seleccionado.ie_nombre || 'Sin IE' }}
                  <span v-if="seleccionado.ugel_nombre"> · {{ seleccionado.ugel_nombre }}</span>
                </p>
                <p v-if="seleccionado.contacto" class="text-[10px] text-slate-400 dark:text-slate-500 mt-1 break-all">
                  Contacto: {{ seleccionado.contacto }}
                </p>
              </div>

              <div>
                <p class="text-[10px] font-black uppercase tracking-wide text-slate-400 dark:text-slate-500 mb-1">
                  Descripción del usuario
                </p>
                <p class="text-[11px] sm:text-xs text-slate-600 dark:text-slate-300 leading-relaxed whitespace-pre-line break-words">
                  {{ seleccionado.descripcion }}
                </p>
              </div>

              <div v-if="seleccionado.adjuntos?.length">
                <p class="text-[10px] font-black uppercase tracking-wide text-slate-400 dark:text-slate-500 mb-1">
                  Adjuntos ({{ seleccionado.adjuntos.length }})
                </p>
                <div class="space-y-1.5">
                  <button
                    v-for="adjunto in seleccionado.adjuntos"
                    :key="adjunto.id"
                    type="button"
                    :disabled="descargandoId === adjunto.id"
                    class="w-full inline-flex items-center gap-2 rounded-xl border border-slate-200 dark:border-slate-800 bg-slate-50/70 dark:bg-slate-950/60 px-3 py-2 text-left hover:border-amber-300 dark:hover:border-amber-700 disabled:opacity-60 transition-colors cursor-pointer"
                    @click="descargarAdjunto(adjunto)"
                  >
                    <Loader2 v-if="descargandoId === adjunto.id" class="w-4 h-4 animate-spin text-slate-400 shrink-0" />
                    <Paperclip v-else class="w-4 h-4 text-slate-400 shrink-0" />
                    <span class="min-w-0 flex-1">
                      <span class="block text-[11px] font-bold text-slate-700 dark:text-slate-200 truncate">
                        {{ adjunto.nombre_original }}
                      </span>
                      <span class="block text-[9px] text-slate-400 dark:text-slate-500">
                        {{ tamanoLegible(adjunto.tamano) }} · {{ formatFecha(adjunto.fecha_creacion) }}
                      </span>
                    </span>
                    <Download class="w-4 h-4 text-slate-400 shrink-0" />
                  </button>
                </div>
              </div>

              <div class="flex flex-wrap gap-x-4 gap-y-1.5 text-[10px] text-slate-400 dark:text-slate-500">
                <span class="inline-flex items-center gap-1">
                  <Monitor class="w-3 h-3" />
                  {{ seleccionado.ruta || 'Pantalla no registrada' }}
                </span>
                <span v-if="seleccionado.navegador" class="inline-flex items-center gap-1 min-w-0">
                  <UserRound class="w-3 h-3 shrink-0" />
                  <span class="truncate max-w-[180px] sm:max-w-[240px]">{{ seleccionado.navegador }}</span>
                </span>
              </div>

              <div class="border-t border-slate-100 dark:border-slate-800 pt-4 space-y-3">
                <div>
                  <label for="atencion-estado" class="block text-xs font-bold text-slate-600 dark:text-slate-300 mb-1.5">
                    Estado del reporte
                  </label>
                  <select
                    id="atencion-estado"
                    v-model="estadoAtencion"
                    :aria-invalid="Boolean(estadoError)"
                    class="w-full rounded-xl border bg-white dark:bg-slate-950 px-3 py-2.5 text-xs font-semibold text-slate-700 dark:text-slate-200 focus:outline-none focus:ring-2"
                    :class="claseCampo(estadoError)"
                  >
                    <option value="pendiente">Pendiente</option>
                    <option value="en_revision">En revisión</option>
                    <option value="resuelto">Resuelto</option>
                    <option value="descartado">Descartado</option>
                  </select>
                  <p v-if="estadoError" class="mt-1.5 text-[10px] font-semibold text-rose-600 dark:text-rose-400">
                    {{ estadoError }}
                  </p>
                </div>

                <div>
                  <div class="flex items-center justify-between gap-2 mb-1.5">
                    <label for="atencion-respuesta" class="block text-xs font-bold text-slate-600 dark:text-slate-300">
                      Respuesta para el usuario
                    </label>
                    <span class="text-[10px] tabular-nums text-slate-400 dark:text-slate-500">
                      {{ respuestaAtencion.length }}/3000
                    </span>
                  </div>
                  <textarea
                    id="atencion-respuesta"
                    v-model="respuestaAtencion"
                    rows="4"
                    maxlength="3000"
                    :aria-invalid="Boolean(respuestaError)"
                    placeholder="Explica qué se revisó, la solución aplicada o los pasos que debe seguir el usuario."
                    class="w-full resize-none rounded-xl border bg-white dark:bg-slate-950 px-3.5 py-3 text-xs text-slate-800 dark:text-slate-100 placeholder:text-slate-400 dark:placeholder:text-slate-500 focus:outline-none focus:ring-2 transition-colors"
                    :class="claseCampo(respuestaError)"
                  ></textarea>
                  <p v-if="respuestaError" class="mt-1.5 text-[10px] font-semibold text-rose-600 dark:text-rose-400">
                    {{ respuestaError }}
                  </p>
                  <p class="text-[10px] text-slate-400 dark:text-slate-500 mt-1">
                    La respuesta será visible en «Mis reportes» del usuario.
                  </p>
                </div>
              </div>
            </div>

            <div
              class="shrink-0 border-t border-slate-100 dark:border-slate-800 p-4 flex flex-col-reverse sm:flex-row gap-2"
              style="padding-bottom: calc(1rem + env(safe-area-inset-bottom))"
            >
              <button
                type="button"
                class="w-full sm:w-auto inline-flex items-center justify-center rounded-xl border-2 border-slate-200 dark:border-slate-700 bg-white dark:bg-slate-800 px-4 py-2.5 text-xs font-bold text-slate-600 dark:text-slate-300 hover:bg-slate-50 dark:hover:bg-slate-700 transition-colors cursor-pointer"
                @click="cerrarAtencion"
              >
                Cancelar
              </button>
              <button
                type="button"
                :disabled="guardando"
                class="w-full sm:flex-1 inline-flex items-center justify-center gap-2 rounded-xl bg-gradient-to-r from-amber-500 to-orange-600 px-4 py-2.5 text-xs font-bold text-white shadow-md shadow-orange-500/20 hover:opacity-95 disabled:opacity-60 disabled:cursor-not-allowed transition-opacity cursor-pointer"
                @click="guardarAtencion"
              >
                <Loader2 v-if="guardando" class="w-4 h-4 animate-spin" />
                <Send v-else class="w-4 h-4" />
                {{ guardando ? 'Guardando…' : 'Guardar atención' }}
              </button>
            </div>
          </div>
        </div>
      </Transition>
    </Teleport>
  </div>
</template>
