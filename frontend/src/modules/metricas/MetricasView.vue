<script setup lang="ts">
import { computed, onMounted, ref, type Component } from 'vue'
import { apiClient } from '../../shared/services/api'
import Navbar from '../../shared/components/Navbar.vue'
import Footer from '../../shared/components/Footer.vue'
import EduBackground from '../../shared/components/EduBackground.vue'
import BaseButton from '../../shared/components/BaseButton.vue'
import AvanceChart from './components/AvanceChart.vue'
import EstudiantesTreemap from './components/EstudiantesTreemap.vue'
import MapaProvincias from './components/MapaProvincias.vue'
import KpiCard from './components/KpiCard.vue'
import EstadoDonut from './components/EstadoDonut.vue'
import TendenciaChart from './components/TendenciaChart.vue'
import CoberturaGrid from './components/CoberturaGrid.vue'
import type {
  AcademicoData,
  CoberturaItem,
  DistribucionData,
  DominioDesempeno,
  MetricaMapa,
  PanelData,
} from './types'
import {
  Activity, AlertTriangle, BarChart3, BookOpen, Building2, Calculator,
  CalendarDays, CheckCircle2, ClipboardList, Clock, Globe2, GraduationCap,
  Layers, Map as MapIcon, MapPin, Medal, RefreshCw, School, Target, TrendingUp,
  Trophy, UserRound, Users,
} from 'lucide-vue-next'
import { useTheme } from '../../shared/composables/useTheme'

const { isDark } = useTheme()

function plural(cantidad: number, singular: string, pluralForm: string): string {
  return `${cantidad} ${cantidad === 1 ? singular : pluralForm}`
}

type KpiTone = 'teal' | 'indigo' | 'amber' | 'emerald' | 'violet' | 'rose' | 'sky'

interface KpiDef {
  label: string
  value: number | string
  hint: string
  icon: Component
  tone: KpiTone
  badge?: string
  progress?: number
}

const panel = ref<PanelData | null>(null)
const loadingPanel = ref(true)
const errorPanel = ref('')
const areaAcademica = ref<'comunicacion' | 'matematica'>('comunicacion')

const academico = ref<AcademicoData | null>(null)
const loadingAcademico = ref(true)
const errorAcademico = ref('')

const distribucion = ref<DistribucionData | null>(null)
const loadingDist = ref(false)
const errorDist = ref('')

async function fetchPanel() {
  loadingPanel.value = true
  errorPanel.value = ''
  try {
    const res = await apiClient.get('/metricas/panel')
    panel.value = res.data
    if (res.data?.rol === 'especialista_dre_matematica') areaAcademica.value = 'matematica'
    else if (res.data?.rol === 'especialista_dre_comunicacion') areaAcademica.value = 'comunicacion'
  } catch (e: any) {
    errorPanel.value = e.response?.data?.detail ?? 'No se pudo cargar el panel de métricas'
  } finally {
    loadingPanel.value = false
  }
}

async function fetchAcademico() {
  loadingAcademico.value = true
  errorAcademico.value = ''
  try {
    const res = await apiClient.get('/metricas/academico')
    academico.value = res.data
  } catch (e: any) {
    errorAcademico.value = e.response?.data?.detail ?? 'No se pudo cargar el rendimiento académico'
  } finally {
    loadingAcademico.value = false
  }
}

async function fetchDistribucion() {
  loadingDist.value = true
  errorDist.value = ''
  try {
    const res = await apiClient.get('/metricas/distribucion')
    distribucion.value = res.data
  } catch (e: any) {
    errorDist.value = e.response?.data?.detail ?? 'No se pudo cargar la distribución territorial'
  } finally {
    loadingDist.value = false
  }
}

const puedeVerTerritorio = computed(() => {
  const tipo = panel.value?.alcance.tipo
  return tipo === 'dre' || tipo === 'ugel'
})

const cargando = computed(() => loadingPanel.value || loadingAcademico.value || loadingDist.value)

async function refrescarTodo() {
  await fetchPanel()
  const tareas: Promise<void>[] = [fetchAcademico()]
  if (puedeVerTerritorio.value) tareas.push(fetchDistribucion())
  await Promise.all(tareas)
}

onMounted(refrescarTodo)

// ── Contexto y rol ───────────────────────────────────────────────────────────
const etiquetasRol: Record<string, string> = {
  especialista_dre_comunicacion: 'Especialista DRE · Comunicación',
  especialista_dre_matematica: 'Especialista DRE · Matemática',
  responsable_ugel: 'Responsable de UGEL',
  director: 'Director de institución',
  auxiliar: 'Auxiliar de institución',
  docente: 'Docente',
  estudiante: 'Estudiante',
}

const rolLabel = computed(() => etiquetasRol[panel.value?.rol ?? ''] ?? panel.value?.rol ?? 'Usuario')

const especialidadArea = computed<{ key: 'comunicacion' | 'matematica'; label: string; icon: Component } | null>(() => {
  if (panel.value?.rol === 'especialista_dre_comunicacion') {
    return { key: 'comunicacion', label: 'Comunicación', icon: BookOpen }
  }
  if (panel.value?.rol === 'especialista_dre_matematica') {
    return { key: 'matematica', label: 'Matemática', icon: Calculator }
  }
  return null
})

const heroGradients: Record<string, string> = {
  dre: 'from-indigo-600 via-violet-600 to-purple-700',
  ugel: 'from-teal-600 via-cyan-600 to-sky-700',
  ie: 'from-violet-600 via-indigo-600 to-blue-700',
  docente: 'from-teal-600 via-emerald-600 to-indigo-700',
}

const heroGradient = computed(() => heroGradients[panel.value?.alcance.tipo ?? 'docente'] ?? heroGradients.docente!)

const heroIcon = computed<Component>(() => {
  switch (panel.value?.alcance.tipo) {
    case 'dre': return Globe2
    case 'ugel': return MapPin
    case 'ie': return Building2
    default: return UserRound
  }
})

const coberturaIcon = computed<Component>(() => {
  switch (panel.value?.alcance.tipo) {
    case 'dre': return MapPin
    case 'ugel': return Building2
    case 'ie': return Users
    default: return ClipboardList
  }
})

const horaActualizacion = computed(() => {
  const iso = panel.value?.generado_en
  if (!iso) return '—'
  return new Date(iso).toLocaleTimeString('es-PE', {
    timeZone: 'America/Lima',
    hour: '2-digit',
    minute: '2-digit',
  })
})

// ── Indicadores por rol ──────────────────────────────────────────────────────
const kpis = computed<KpiDef[]>(() => {
  const data = panel.value
  if (!data) return []
  const r = data.resumen

  if (data.alcance.tipo === 'dre') {
    return [
      {
        label: 'UGEL monitoreadas', value: r.ugeles,
        hint: plural(r.instituciones, 'institución educativa', 'instituciones educativas'),
        icon: MapPin, tone: 'teal', badge: 'Red',
      },
      {
        label: 'Instituciones', value: r.instituciones,
        hint: `${plural(r.docentes, 'docente', 'docentes')} en el sistema`,
        icon: Building2, tone: 'indigo', badge: 'Cobertura',
      },
      {
        label: 'Estudiantes', value: r.estudiantes,
        hint: plural(r.examenes, 'evaluación generada', 'evaluaciones generadas'),
        icon: GraduationCap, tone: 'violet', badge: 'Comunidad',
      },
      {
        label: 'Avance del sistema', value: `${r.avance_pct}%`,
        hint: `${r.completados} de ${plural(r.asignaciones, 'evaluación', 'evaluaciones')} completadas`,
        icon: Target, tone: 'emerald', badge: 'Progreso', progress: r.avance_pct,
      },
    ]
  }

  if (data.alcance.tipo === 'ugel') {
    return [
      {
        label: 'Instituciones', value: r.instituciones,
        hint: `${plural(r.docentes, 'docente', 'docentes')} en tu UGEL`,
        icon: Building2, tone: 'teal', badge: 'Red',
      },
      {
        label: 'Docentes', value: r.docentes,
        hint: plural(r.examenes, 'evaluación generada', 'evaluaciones generadas'),
        icon: Users, tone: 'indigo', badge: 'Equipo',
      },
      {
        label: 'Estudiantes', value: r.estudiantes,
        hint: plural(r.asignaciones, 'evaluación asignada', 'evaluaciones asignadas'),
        icon: GraduationCap, tone: 'violet', badge: 'Matrícula',
      },
      {
        label: 'Avance', value: `${r.avance_pct}%`,
        hint: `${r.completados} de ${plural(r.asignaciones, 'evaluación', 'evaluaciones')} completadas`,
        icon: Target, tone: 'emerald', badge: 'Progreso', progress: r.avance_pct,
      },
    ]
  }

  if (data.alcance.tipo === 'ie') {
    return [
      {
        label: 'Docentes', value: r.docentes,
        hint: plural(r.examenes, 'evaluación generada', 'evaluaciones generadas'),
        icon: Users, tone: 'teal', badge: 'Equipo',
      },
      {
        label: 'Estudiantes', value: r.estudiantes,
        hint: plural(r.asignaciones, 'evaluación asignada', 'evaluaciones asignadas'),
        icon: GraduationCap, tone: 'indigo', badge: 'Matrícula',
      },
      {
        label: 'Evaluaciones', value: r.asignaciones,
        hint: `${r.completados} completadas · ${r.en_progreso} en curso`,
        icon: ClipboardList, tone: 'violet', badge: 'Actividad',
      },
      {
        label: 'Avance institucional', value: `${r.avance_pct}%`,
        hint: plural(r.sin_iniciar, 'evaluación pendiente', 'evaluaciones pendientes'),
        icon: Target, tone: 'emerald', badge: 'Progreso', progress: r.avance_pct,
      },
    ]
  }

  return [
    {
      label: 'Exámenes generados', value: r.examenes,
      hint: `${r.examenes_lectura} comunicación · ${r.examenes_matematica} matemática`,
      icon: BarChart3, tone: 'teal', badge: 'Producción',
    },
    {
      label: 'Evaluaciones asignadas', value: r.asignaciones,
      hint: `${r.completados} completadas por tus estudiantes`,
      icon: ClipboardList, tone: 'indigo', badge: 'Gestión',
    },
    {
      label: 'Estudiantes evaluados', value: r.estudiantes,
      hint: plural(r.en_progreso, 'evaluación en curso', 'evaluaciones en curso'),
      icon: GraduationCap, tone: 'violet', badge: 'Impacto',
    },
    {
      label: 'Avance de tus evaluaciones', value: `${r.avance_pct}%`,
      hint: plural(r.sin_iniciar, 'evaluación pendiente', 'evaluaciones pendientes'),
      icon: Target, tone: 'emerald', badge: 'Progreso', progress: r.avance_pct,
    },
  ]
})

// ── Composición por área y estado ────────────────────────────────────────────
const areaTotal = computed(() => {
  const areas = panel.value?.areas
  if (!areas) return 0
  return areas.lectura.examenes + areas.matematica.examenes
})

const areaSegments = computed(() => {
  const areas = panel.value?.areas
  if (!areas) return []
  const total = areaTotal.value
  const segmentos = [
    {
      key: 'lectura', label: 'Comunicación', color: '#2dd4bf',
      value: areas.lectura.examenes,
      pct: total ? Math.round((areas.lectura.examenes / total) * 100) : 0,
    },
    {
      key: 'matematica', label: 'Matemática', color: '#818cf8',
      value: areas.matematica.examenes,
      pct: total ? Math.round((areas.matematica.examenes / total) * 100) : 0,
    },
  ]
  return especialidadArea.value?.key === 'matematica' ? segmentos.reverse() : segmentos
})

const estadoSegments = computed(() => {
  const estados = panel.value?.estados
  if (!estados) return []
  const total = estados.total
  const base = [
    { key: 'completadas', label: 'Completadas', value: estados.completadas, color: '#10b981' },
    { key: 'en_progreso', label: 'En progreso', value: estados.en_progreso, color: '#f59e0b' },
    { key: 'sin_iniciar', label: 'Pendientes', value: estados.sin_iniciar, color: isDark.value ? '#475569' : '#cbd5e1' },
  ]
  return base.map((segment) => ({
    ...segment,
    pct: total ? Math.round((segment.value / total) * 100) : 0,
  }))
})

const totalTendencia = computed(() =>
  panel.value?.tendencia.reduce((acc, punto) => acc + punto.total, 0) ?? 0,
)

// ── Cobertura ────────────────────────────────────────────────────────────────
const coberturaModo = computed<'territorio' | 'docente' | 'evaluacion'>(() => {
  const tipo = panel.value?.alcance.tipo
  if (tipo === 'ie') return 'docente'
  if (tipo === 'docente') return 'evaluacion'
  return 'territorio'
})

const coberturaItems = computed<CoberturaItem[]>(() => panel.value?.cobertura.items ?? [])

function tieneActividad(item: CoberturaItem): boolean {
  return item.asignaciones > 0
    || (item.examenes ?? 0) > 0
    || (item.participantes ?? 0) > 0
}

const coberturaConActividad = computed(() =>
  coberturaItems.value.filter(tieneActividad).length,
)

const coberturaSinActividad = computed(() =>
  coberturaItems.value.length - coberturaConActividad.value,
)

const mejorCobertura = computed(() => {
  const conDatos = coberturaItems.value.filter((item) => item.asignaciones > 0 && item.avance_pct > 0)
  if (!conDatos.length) return null
  return conDatos.reduce((best, item) => (item.avance_pct > best.avance_pct ? item : best))
})

const entidadLabel = computed(() => {
  switch (panel.value?.alcance.tipo) {
    case 'dre': return 'UGEL'
    case 'ugel': return 'instituciones'
    case 'ie': return 'docentes'
    default: return 'evaluaciones'
  }
})

const entidadLabelSingular = computed(() => {
  switch (panel.value?.alcance.tipo) {
    case 'dre': return 'UGEL'
    case 'ugel': return 'institución'
    case 'ie': return 'docente'
    default: return 'evaluación'
  }
})

const entidadTexto = computed(() =>
  plural(coberturaItems.value.length, entidadLabelSingular.value, entidadLabel.value),
)

const insightHero = computed(() => {
  const data = panel.value
  if (!data) return ''
  if (data.alcance.tipo === 'docente') {
    return plural(totalTendencia.value, 'examen generado', 'exámenes generados') + ' en los últimos 6 meses'
  }
  return `${coberturaConActividad.value} de ${entidadTexto.value} con actividad registrada`
})

// ── Rendimiento académico ────────────────────────────────────────────────────
const promediosAcademicos = computed(() => {
  if (!academico.value) return []
  const lista = [
    { key: 'comunicacion', label: 'Comunicación', icon: BookOpen, ...academico.value.promedios.comunicacion },
    { key: 'matematica', label: 'Matemática', icon: Calculator, ...academico.value.promedios.matematica },
  ]
  return especialidadArea.value?.key === 'matematica' ? lista.reverse() : lista
})

const nivelesAcademicos = computed(() => {
  const d = academico.value?.distribucion_niveles
  if (!d) return []
  const total = d.total || 0
  return [
    { key: 'satisfactorio', label: 'Satisfactorio', count: d.satisfactorio, bar: 'from-emerald-400 to-teal-500', dot: 'bg-emerald-500' },
    { key: 'proceso', label: 'En proceso', count: d.proceso, bar: 'from-amber-400 to-orange-500', dot: 'bg-amber-500' },
    { key: 'inicio', label: 'En inicio', count: d.inicio, bar: 'from-orange-400 to-rose-500', dot: 'bg-orange-500' },
    { key: 'pre_inicio', label: 'Pre inicio', count: d.pre_inicio, bar: 'from-rose-400 to-red-500', dot: 'bg-rose-500' },
  ].map((nivel) => ({ ...nivel, pct: total ? Math.round((nivel.count / total) * 100) : 0 }))
})

const dominioSeleccionado = computed<DominioDesempeno[]>(() => {
  const lista = academico.value?.dominio_desempenos?.[areaAcademica.value] ?? []
  return [...lista].sort((a, b) => a.porcentaje - b.porcentaje).slice(0, 6)
})

function nivelAcademicoLabel(nivel: string | null): string {
  const labels: Record<string, string> = {
    AD: 'Logro destacado',
    A: 'Logro esperado',
    B: 'En proceso',
    C: 'En inicio',
  }
  return nivel ? labels[nivel] ?? nivel : 'Sin datos'
}

function colorNivelAcademico(nivel: string | null): string {
  if (!nivel) return 'text-slate-400 dark:text-slate-500'
  if (nivel === 'AD') return 'text-emerald-500'
  if (nivel === 'A') return 'text-teal-500'
  if (nivel === 'B') return 'text-amber-500'
  return 'text-rose-500'
}

// ── Explorador territorial ───────────────────────────────────────────────────
type VistaDistribucion = 'graficos' | 'mapa'

const vistaDistribucion = ref<VistaDistribucion>('graficos')
const mapaMetrica = ref<MetricaMapa>('avance')
const provinciaSeleccionada = ref<string | null>(null)

function normalizarProvincia(texto: string): string {
  return texto
    .normalize('NFD')
    .replace(/[\u0300-\u036f]/g, '')
    .trim()
    .toLowerCase()
}

const esDre = computed(() => (distribucion.value?.rol ?? '').startsWith('especialista_dre'))

const avanceItems = computed(() => {
  if (!distribucion.value) return []
  return esDre.value
    ? distribucion.value.avance_por_ugel
    : distribucion.value.avance_por_institucion
})

const avanceTitulo = computed(() => (
  esDre.value ? 'Avance por UGEL' : 'Avance por institución'
))

const avanceSubtitulo = computed(() => (
  esDre.value
    ? 'Evaluaciones con al menos un intento completado en cada UGEL.'
    : 'Evaluaciones con al menos un intento completado en cada institución.'
))

const avanceGlobalPct = computed(() => {
  const totales = distribucion.value?.totales
  if (!totales || totales.asignaciones === 0) return 0
  return Math.min(100, Math.round((totales.completados / totales.asignaciones) * 100))
})

const institucionesConEstudiantes = computed(() => distribucion.value?.totales.instituciones ?? 0)

const provinciasConDatos = computed(() => {
  if (!distribucion.value) return []

  const mapa = new Map<string, {
    nombre: string
    estudiantes: number
    asignaciones: number
    completados: number
    avancePct: number
  }>()

  const asegurar = (nombre: string) => {
    const key = normalizarProvincia(nombre)
    let item = mapa.get(key)
    if (!item) {
      item = { nombre, estudiantes: 0, asignaciones: 0, completados: 0, avancePct: 0 }
      mapa.set(key, item)
    }
    return item
  }

  for (const item of distribucion.value.avance_por_ugel) {
    if (!item.provincia) continue
    const provincia = asegurar(item.provincia)
    provincia.asignaciones += item.asignaciones
    provincia.completados += item.completados
  }

  for (const item of distribucion.value.estudiantes_por_institucion) {
    if (!item.provincia) continue
    asegurar(item.provincia).estudiantes += item.estudiantes
  }

  const lista = [...mapa.values()]
  for (const provincia of lista) {
    provincia.avancePct = provincia.asignaciones > 0
      ? Math.min(100, Math.round((provincia.completados / provincia.asignaciones) * 100))
      : 0
  }

  return lista.sort((a, b) => (
    b.estudiantes - a.estudiantes
    || b.asignaciones - a.asignaciones
    || a.nombre.localeCompare(b.nombre)
  ))
})

const provinciaActiva = computed(() => {
  if (provinciaSeleccionada.value) return provinciaSeleccionada.value
  const lista = provinciasConDatos.value
  if (!lista.length) return null
  if (mapaMetrica.value === 'avance') {
    const porAvance = [...lista].sort((a, b) => (
      b.avancePct - a.avancePct
      || b.asignaciones - a.asignaciones
      || b.estudiantes - a.estudiantes
      || a.nombre.localeCompare(b.nombre)
    ))
    return porAvance[0]?.nombre ?? null
  }
  return lista[0]?.nombre ?? null
})

const detalleProvincia = computed(() => {
  const nombre = provinciaActiva.value
  if (!nombre || !distribucion.value) return null

  const key = normalizarProvincia(nombre)
  const ugeles = distribucion.value.avance_por_ugel.filter(
    (item) => item.provincia && normalizarProvincia(item.provincia) === key,
  )
  const instituciones = distribucion.value.estudiantes_por_institucion
    .filter((item) => item.provincia && normalizarProvincia(item.provincia) === key)
    .sort((a, b) => b.estudiantes - a.estudiantes)

  const asignaciones = ugeles.reduce((acc, item) => acc + item.asignaciones, 0)
  const completados = ugeles.reduce((acc, item) => acc + item.completados, 0)
  const estudiantes = instituciones.reduce((acc, item) => acc + item.estudiantes, 0)

  const ugelesReales = ugeles.filter((item) => !item.nombre.toLowerCase().startsWith('sin ugel'))

  return {
    nombre,
    ugelLabel: ugelesReales.length === 0
      ? 'Sin UGEL en tu ámbito'
      : ugelesReales.length === 1
        ? ugelesReales[0]?.nombre ?? 'Sin UGEL en tu ámbito'
        : `${ugelesReales.length} UGELs en la provincia`,
    asignaciones,
    completados,
    estudiantes,
    instituciones: instituciones.length,
    avancePct: asignaciones > 0 ? Math.min(100, Math.round((completados / asignaciones) * 100)) : 0,
    topInstituciones: instituciones.slice(0, 5),
  }
})

const mapaTitulo = computed(() => (
  mapaMetrica.value === 'avance' ? 'Mapa de avance por provincia' : 'Mapa de estudiantes por provincia'
))

const mapaSubtitulo = computed(() => (
  mapaMetrica.value === 'avance'
    ? 'Selecciona una provincia para ver el detalle de su avance.'
    : 'Selecciona una provincia para ver sus estudiantes por institución.'
))
</script>

<template>
  <div class="min-h-screen flex flex-col bg-slate-50 dark:bg-[#0f111a] transition-colors font-sans">
    <EduBackground />
    <Navbar title="Dashboard de Métricas" subtitle="Analítica institucional adaptada a tu rol" :show-home="true" />

    <main class="flex-1 w-full max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-5 md:py-8 space-y-5 md:space-y-8 relative z-10">

      <!-- Barra de contexto y actualización -->
      <div class="flex flex-col md:flex-row md:items-center justify-between gap-3">
        <div class="flex items-center gap-2 min-w-0 text-[11px] font-black uppercase tracking-widest text-slate-400 dark:text-slate-500">
          <Activity class="w-4 h-4 text-indigo-500 shrink-0" />
          <span class="truncate">Panel de control</span>
          <span class="hidden md:inline-flex items-center gap-2 min-w-0">
            <span class="w-1 h-1 rounded-full bg-slate-300 dark:bg-slate-700 shrink-0"></span>
            <span class="truncate">{{ rolLabel }}</span>
          </span>
        </div>
        <div class="flex items-center gap-2">
          <span class="hidden md:inline-flex items-center gap-1.5 text-[11px] font-bold text-slate-400 dark:text-slate-500">
            <Clock class="w-3.5 h-3.5" />
            Actualizado {{ horaActualizacion }}
          </span>
          <BaseButton type="button" size="sm" :disabled="cargando" @click="refrescarTodo">
            <template #icon>
              <RefreshCw class="w-3.5 h-3.5" :class="{ 'animate-spin': cargando }" />
            </template>
            Actualizar
          </BaseButton>
        </div>
      </div>

      <!-- Error principal -->
      <div v-if="errorPanel" class="rounded-2xl border border-red-200 dark:border-red-500/30 bg-red-50 dark:bg-red-500/10 p-5 flex flex-col sm:flex-row sm:items-center justify-between gap-3">
        <span class="flex items-center gap-3 text-sm font-bold text-red-600 dark:text-red-400">
          <AlertTriangle class="w-5 h-5 shrink-0" />
          {{ errorPanel }}
        </span>
        <button type="button" class="px-4 py-2 rounded-xl bg-red-100 dark:bg-red-500/20 text-red-700 dark:text-red-300 text-xs font-bold hover:bg-red-200 dark:hover:bg-red-500/30 transition-colors cursor-pointer" @click="refrescarTodo">
          Reintentar
        </button>
      </div>

      <!-- Carga inicial -->
      <div v-if="loadingPanel && !panel" class="space-y-5">
        <div class="h-64 rounded-2xl bg-white dark:bg-slate-900 border border-slate-300/60 dark:border-slate-800 animate-pulse"></div>
        <div class="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
          <div v-for="n in 4" :key="n" class="h-36 rounded-2xl bg-white dark:bg-slate-900 border border-slate-300/60 dark:border-slate-800 animate-pulse"></div>
        </div>
        <div class="grid grid-cols-1 lg:grid-cols-12 gap-5">
          <div class="lg:col-span-7 h-72 rounded-2xl bg-white dark:bg-slate-900 border border-slate-300/60 dark:border-slate-800 animate-pulse"></div>
          <div class="lg:col-span-5 h-72 rounded-2xl bg-white dark:bg-slate-900 border border-slate-300/60 dark:border-slate-800 animate-pulse"></div>
        </div>
      </div>

      <template v-if="panel">
        <!-- ── Hero de contexto ─────────────────────────────────────────────── -->
        <section class="relative overflow-hidden rounded-2xl bg-gradient-to-br shadow-xl shadow-indigo-500/10" :class="heroGradient">
          <div class="absolute inset-0 opacity-[0.12] bg-[radial-gradient(circle,white_1px,transparent_1px)] bg-[length:22px_22px]"></div>
          <div class="absolute -top-28 -right-20 w-72 h-72 bg-white/10 rounded-full blur-3xl"></div>
          <div class="absolute -bottom-32 -left-16 w-72 h-72 bg-slate-900/20 rounded-full blur-3xl"></div>

          <div class="relative p-5 sm:p-7 lg:p-8 grid grid-cols-1 lg:grid-cols-[1fr_340px] gap-6 lg:gap-10 items-center">
            <div class="min-w-0">
              <span class="inline-flex items-center gap-2 rounded-full bg-white/15 border border-white/20 px-3 py-1 text-[10px] font-black uppercase tracking-widest text-white/90">
                <component :is="heroIcon" class="w-3.5 h-3.5" />
                {{ panel.alcance.etiqueta }}
              </span>
              <h2 class="mt-4 text-2xl sm:text-3xl lg:text-4xl font-black text-white tracking-tight leading-tight">
                {{ panel.alcance.nombre }}
              </h2>
              <p class="mt-2 text-sm font-semibold text-white/75 max-w-xl">{{ panel.alcance.contexto }}</p>

              <div class="mt-4 flex flex-wrap items-center gap-2">
                <span class="inline-flex items-center gap-1.5 rounded-full bg-white/10 border border-white/15 px-2.5 py-1 text-[10px] font-bold text-white/80">
                  <component :is="heroIcon" class="w-3 h-3" />
                  {{ rolLabel }}
                </span>
                <span v-if="especialidadArea" class="inline-flex items-center gap-1.5 rounded-full bg-white/10 border border-white/15 px-2.5 py-1 text-[10px] font-bold text-white/80">
                  <component :is="especialidadArea.icon" class="w-3 h-3" />
                  Énfasis {{ especialidadArea.label }}
                </span>
                <span class="inline-flex items-center gap-1.5 rounded-full bg-white/10 border border-white/15 px-2.5 py-1 text-[10px] font-bold text-white/80">
                  <CalendarDays class="w-3 h-3" />
                  Últimos 6 meses
                </span>
                <span class="inline-flex items-center gap-1.5 rounded-full bg-white/10 border border-white/15 px-2.5 py-1 text-[10px] font-bold text-white/80">
                  <ClipboardList class="w-3 h-3" />
                  {{ plural(panel.resumen.asignaciones, 'evaluación', 'evaluaciones') }}
                </span>
              </div>

              <p class="mt-5 flex items-center gap-2 text-[11px] font-bold text-white/80">
                <Trophy class="w-3.5 h-3.5 text-amber-300 shrink-0" />
                {{ insightHero }}
              </p>
            </div>

            <div class="rounded-2xl bg-white/10 border border-white/15 backdrop-blur-sm p-4 sm:p-5 w-full">
              <div class="flex items-center justify-between gap-3 mb-3">
                <p class="text-[9px] font-black uppercase tracking-[0.18em] text-white/70">Composición por área</p>
                <span class="text-[10px] font-bold text-white/60">{{ areaTotal }} exámenes</span>
              </div>
              <div class="flex flex-col min-[440px]:flex-row items-center gap-4 min-[440px]:gap-5">
                <EstadoDonut
                  :segments="areaSegments"
                  :total="areaTotal"
                  :center-value="String(areaTotal)"
                  center-label="exámenes"
                  :size="132"
                  on-dark
                />
                <div class="w-full min-[440px]:flex-1 min-w-0 space-y-3">
                  <div v-for="segment in areaSegments" :key="segment.key">
                    <div class="flex items-center justify-between gap-2">
                      <span class="flex items-center gap-1.5 text-[11px] font-bold text-white/85">
                        <span class="w-2 h-2 rounded-full" :style="{ backgroundColor: segment.color }"></span>
                        {{ segment.label }}
                      </span>
                      <span class="text-[11px] font-black text-white tabular-nums">{{ segment.value }}</span>
                    </div>
                    <div class="mt-1.5 h-1.5 rounded-full bg-white/15 overflow-hidden">
                      <div class="h-full rounded-full transition-all duration-1000" :style="{ width: `${segment.pct}%`, backgroundColor: segment.color }"></div>
                    </div>
                  </div>
                  <p class="text-[10px] font-semibold text-white/60 leading-snug">
                    Distribución de la producción de evaluaciones entre ambas áreas curriculares.
                  </p>
                </div>
              </div>
            </div>
          </div>
        </section>

        <!-- ── Indicadores clave ────────────────────────────────────────────── -->
        <section class="grid grid-cols-2 lg:grid-cols-4 gap-3 sm:gap-4">
          <KpiCard
            v-for="kpi in kpis"
            :key="kpi.label"
            :label="kpi.label"
            :value="kpi.value"
            :hint="kpi.hint"
            :icon="kpi.icon"
            :tone="kpi.tone"
            :badge="kpi.badge"
            :progress="kpi.progress"
          />
        </section>

        <!-- ── Ritmo y estado ──────────────────────────────────────────────── -->
        <section class="grid grid-cols-1 lg:grid-cols-12 gap-5">
          <div class="lg:col-span-7 rounded-2xl border border-slate-300/60 dark:border-slate-800 bg-white dark:bg-slate-900 p-5 md:p-6 shadow-sm">
            <div class="flex flex-col sm:flex-row sm:items-start justify-between gap-3 mb-5">
              <div class="flex items-start gap-3">
                <div class="w-10 h-10 rounded-xl bg-indigo-50 dark:bg-indigo-500/10 border border-indigo-100 dark:border-indigo-500/20 flex items-center justify-center text-indigo-600 dark:text-indigo-400 shrink-0">
                  <TrendingUp class="w-5 h-5" />
                </div>
                <div>
                  <h3 class="text-base font-black text-slate-800 dark:text-white leading-tight">Ritmo de generación</h3>
                  <p class="text-[11px] font-semibold text-slate-400 dark:text-slate-500 mt-0.5">Exámenes creados en los últimos seis meses.</p>
                </div>
              </div>
              <div class="flex items-center gap-3 self-start">
                <span class="inline-flex items-center gap-1.5 text-[10px] font-bold text-slate-500 dark:text-slate-400">
                  <span class="w-2 h-2 rounded-full bg-teal-400"></span> Lectura
                </span>
                <span class="inline-flex items-center gap-1.5 text-[10px] font-bold text-slate-500 dark:text-slate-400">
                  <span class="w-2 h-2 rounded-full bg-indigo-400"></span> Matemática
                </span>
                <span class="hidden xl:inline-flex items-center gap-1 rounded-full bg-slate-100 dark:bg-slate-800 px-2.5 py-1 text-[10px] font-black text-slate-600 dark:text-slate-300 tabular-nums whitespace-nowrap shrink-0">
                  {{ totalTendencia }} en 6 meses
                </span>
              </div>
            </div>
            <TendenciaChart v-if="totalTendencia > 0" :data="panel.tendencia" />
            <div v-else class="h-[232px] flex flex-col items-center justify-center text-center">
              <BarChart3 class="w-8 h-8 text-slate-300 dark:text-slate-600 mb-3" />
              <p class="text-[11px] font-black uppercase tracking-widest text-slate-400 dark:text-slate-500">Sin exámenes en el periodo</p>
              <p class="text-[10px] font-semibold text-slate-400 dark:text-slate-500 mt-1">La actividad de generación aparecerá aquí.</p>
            </div>
          </div>

          <div class="lg:col-span-5 rounded-2xl border border-slate-300/60 dark:border-slate-800 bg-white dark:bg-slate-900 p-5 md:p-6 shadow-sm">
            <div class="flex items-start gap-3 mb-4">
              <div class="w-10 h-10 rounded-xl bg-emerald-50 dark:bg-emerald-500/10 border border-emerald-100 dark:border-emerald-500/20 flex items-center justify-center text-emerald-600 dark:text-emerald-400 shrink-0">
                <CheckCircle2 class="w-5 h-5" />
              </div>
              <div>
                <h3 class="text-base font-black text-slate-800 dark:text-white leading-tight">Estado de las evaluaciones</h3>
                <p class="text-[11px] font-semibold text-slate-400 dark:text-slate-500 mt-0.5">Seguimiento del avance real de las asignaciones.</p>
              </div>
            </div>

            <div class="flex flex-col sm:flex-row items-center gap-5">
              <EstadoDonut
                :segments="estadoSegments"
                :total="panel.estados.total"
                :center-value="`${panel.resumen.avance_pct}%`"
                center-label="Avance global"
                :size="150"
              />
              <div class="flex-1 w-full space-y-3.5">
                <div v-for="segment in estadoSegments" :key="segment.key">
                  <div class="flex items-center justify-between gap-2 mb-1">
                    <span class="flex items-center gap-1.5 text-[11px] font-bold text-slate-600 dark:text-slate-300">
                      <span class="w-2 h-2 rounded-full" :style="{ backgroundColor: segment.color }"></span>
                      {{ segment.label }}
                    </span>
                    <span class="text-[11px] font-black text-slate-800 dark:text-white tabular-nums">
                      {{ segment.value }} <span class="text-slate-400 dark:text-slate-500 font-bold">({{ segment.pct }}%)</span>
                    </span>
                  </div>
                  <div class="h-1.5 rounded-full bg-slate-100 dark:bg-slate-800 overflow-hidden">
                    <div class="h-full rounded-full transition-all duration-1000" :style="{ width: `${segment.pct}%`, backgroundColor: segment.color }"></div>
                  </div>
                </div>
                <div class="pt-2 border-t border-slate-100 dark:border-slate-800 flex items-center justify-between text-[10px] font-bold text-slate-400 dark:text-slate-500">
                  <span>Total de evaluaciones</span>
                  <span class="text-slate-800 dark:text-white font-black">{{ panel.estados.total }}</span>
                </div>
              </div>
            </div>
          </div>
        </section>

        <!-- ── Cobertura adaptada al rol ───────────────────────────────────── -->
        <section class="space-y-4">
          <div class="flex flex-col sm:flex-row sm:items-start justify-between gap-3">
            <div class="flex items-start gap-3">
              <div class="w-10 h-10 rounded-xl bg-teal-50 dark:bg-teal-500/10 border border-teal-100 dark:border-teal-500/20 flex items-center justify-center text-teal-600 dark:text-teal-400 shrink-0">
                <component :is="coberturaIcon" class="w-5 h-5" />
              </div>
              <div>
                <h2 class="text-lg md:text-xl font-black text-slate-800 dark:text-white leading-tight">{{ panel.cobertura.titulo }}</h2>
                <p class="text-[11px] font-semibold text-slate-400 dark:text-slate-500 mt-0.5">{{ panel.cobertura.subtitulo }}</p>
              </div>
            </div>
            <div class="flex flex-wrap items-center gap-2 self-start">
              <span class="inline-flex items-center gap-1.5 rounded-full bg-slate-100 dark:bg-slate-800 px-2.5 py-1 text-[10px] font-bold text-slate-600 dark:text-slate-300">
                <Layers class="w-3 h-3" />
                {{ entidadTexto }}
              </span>
              <span class="inline-flex items-center gap-1.5 rounded-full bg-emerald-50 dark:bg-emerald-500/10 px-2.5 py-1 text-[10px] font-bold text-emerald-600 dark:text-emerald-400">
                <span class="w-1.5 h-1.5 rounded-full bg-emerald-500"></span>
                {{ coberturaConActividad }} con actividad
              </span>
              <span v-if="coberturaSinActividad > 0" class="inline-flex items-center gap-1.5 rounded-full bg-amber-50 dark:bg-amber-500/10 px-2.5 py-1 text-[10px] font-bold text-amber-600 dark:text-amber-400">
                <span class="w-1.5 h-1.5 rounded-full bg-amber-500"></span>
                {{ coberturaSinActividad }} sin actividad
              </span>
              <span v-if="mejorCobertura" class="hidden lg:inline-flex items-center gap-1.5 rounded-full bg-indigo-50 dark:bg-indigo-500/10 px-2.5 py-1 text-[10px] font-bold text-indigo-600 dark:text-indigo-400 max-w-[220px]">
                <Trophy class="w-3 h-3 shrink-0" />
                <span class="truncate">Mejor avance: {{ mejorCobertura.nombre }} ({{ mejorCobertura.avance_pct }}%)</span>
              </span>
            </div>
          </div>

          <CoberturaGrid :items="coberturaItems" :modo="coberturaModo" />
        </section>

        <!-- ── Rendimiento académico ───────────────────────────────────────── -->
        <section class="space-y-4">
          <div class="flex flex-col sm:flex-row sm:items-end justify-between gap-3">
            <div class="flex items-start gap-3">
              <div class="w-10 h-10 rounded-xl bg-violet-50 dark:bg-violet-500/10 border border-violet-100 dark:border-violet-500/20 flex items-center justify-center text-violet-600 dark:text-violet-400 shrink-0">
                <Medal class="w-5 h-5" />
              </div>
              <div>
                <h2 class="text-lg md:text-xl font-black text-slate-800 dark:text-white leading-tight">Rendimiento académico</h2>
                <p class="text-[11px] font-semibold text-slate-400 dark:text-slate-500 mt-0.5">Resultados de aprendizaje en el ámbito de tu rol.</p>
              </div>
            </div>
            <span class="inline-flex items-center gap-2 self-start rounded-xl border border-slate-300 dark:border-slate-700 bg-white dark:bg-slate-900 px-3 py-2 text-[11px] font-bold text-slate-500 dark:text-slate-400 shadow-sm">
              <Users class="w-3.5 h-3.5 text-violet-500" />
              {{ plural(academico?.total_evaluados ?? 0, 'estudiante evaluado', 'estudiantes evaluados') }}
            </span>
          </div>

          <div v-if="errorAcademico" class="rounded-2xl border border-red-200 dark:border-red-500/30 bg-red-50 dark:bg-red-500/10 p-4 flex flex-col sm:flex-row sm:items-center justify-between gap-3">
            <span class="flex items-center gap-2 text-xs font-bold text-red-600 dark:text-red-400">
              <AlertTriangle class="w-4 h-4 shrink-0" /> {{ errorAcademico }}
            </span>
            <button type="button" class="px-3 py-1.5 rounded-xl bg-red-100 dark:bg-red-500/20 text-red-700 dark:text-red-300 text-[11px] font-bold hover:bg-red-200 dark:hover:bg-red-500/30 transition-colors cursor-pointer" @click="fetchAcademico">Reintentar</button>
          </div>

          <div v-else-if="loadingAcademico && !academico" class="grid grid-cols-1 lg:grid-cols-3 gap-4">
            <div v-for="n in 3" :key="n" class="h-72 rounded-2xl bg-white dark:bg-slate-900 border border-slate-300/60 dark:border-slate-800 animate-pulse"></div>
          </div>

          <div v-else-if="academico && academico.total_evaluados === 0" class="rounded-2xl border border-dashed border-slate-300 dark:border-slate-800 bg-white dark:bg-slate-900 p-10 text-center">
            <div class="w-14 h-14 rounded-2xl bg-slate-50 dark:bg-slate-800 flex items-center justify-center mx-auto mb-4">
              <Medal class="w-7 h-7 text-slate-300 dark:text-slate-600" />
            </div>
            <p class="text-sm font-black text-slate-700 dark:text-slate-200">Aún no hay resultados académicos</p>
            <p class="text-[11px] font-semibold text-slate-400 dark:text-slate-500 mt-1 max-w-md mx-auto">
              Los promedios y niveles de logro aparecerán cuando los estudiantes completen sus evaluaciones en este ámbito.
            </p>
          </div>

          <div v-else-if="academico" class="grid grid-cols-1 lg:grid-cols-3 gap-4">
            <!-- Promedios -->
            <div class="rounded-2xl border border-slate-300/60 dark:border-slate-800 bg-white dark:bg-slate-900 p-5 shadow-sm">
              <div class="flex items-center justify-between gap-3 mb-1">
                <h3 class="text-sm font-black text-slate-800 dark:text-white flex items-center gap-2">
                  <span class="w-1.5 h-5 rounded-full bg-teal-500"></span>
                  Promedios por área
                </h3>
                <span class="text-[10px] font-bold text-slate-400 dark:text-slate-500">Escala vigesimal</span>
              </div>
              <p class="text-[11px] font-semibold text-slate-400 dark:text-slate-500 mb-5">Nota promedio del último intento por evaluación.</p>

              <div class="space-y-5">
                <div v-for="area in promediosAcademicos" :key="area.key">
                  <div class="flex items-center justify-between gap-3 mb-2">
                    <div class="flex items-center gap-2.5 min-w-0">
                      <div
                        class="w-8 h-8 rounded-lg flex items-center justify-center shrink-0"
                        :class="area.key === 'comunicacion'
                          ? 'bg-teal-50 dark:bg-teal-500/10 text-teal-600 dark:text-teal-400'
                          : 'bg-indigo-50 dark:bg-indigo-500/10 text-indigo-600 dark:text-indigo-400'"
                      >
                        <component :is="area.icon" class="w-4 h-4" />
                      </div>
                      <div class="min-w-0">
                        <p class="text-xs font-black text-slate-700 dark:text-slate-200 uppercase tracking-tight truncate">{{ area.label }}</p>
                        <p class="text-[10px] font-bold text-slate-400 dark:text-slate-500">{{ plural(area.evaluados, 'resultado', 'resultados') }}</p>
                      </div>
                    </div>
                    <div class="text-right shrink-0">
                      <span class="text-2xl font-black text-slate-800 dark:text-white tabular-nums">{{ area.nota_promedio ?? '—' }}</span>
                      <span class="text-[10px] font-bold text-slate-400"> /20</span>
                      <p class="text-[9px] font-black uppercase tracking-wide mt-0.5" :class="colorNivelAcademico(area.nivel_cneb)">
                        {{ nivelAcademicoLabel(area.nivel_cneb) }}
                      </p>
                    </div>
                  </div>
                  <div class="h-1.5 rounded-full bg-slate-100 dark:bg-slate-800 overflow-hidden">
                    <div
                      class="h-full rounded-full bg-gradient-to-r transition-all duration-1000"
                      :class="area.key === 'comunicacion' ? 'from-teal-400 to-emerald-500' : 'from-indigo-400 to-purple-500'"
                      :style="{ width: `${Math.min(100, ((area.nota_promedio ?? 0) / 20) * 100)}%` }"
                    ></div>
                  </div>
                </div>
              </div>

              <div class="mt-5 pt-4 border-t border-slate-100 dark:border-slate-800 flex items-center justify-between">
                <span class="text-[10px] font-black uppercase tracking-widest text-slate-400 dark:text-slate-500">Promedio general</span>
                <span class="text-lg font-black text-slate-800 dark:text-white tabular-nums">
                  {{ academico.promedios.general.nota_promedio ?? '—' }}<span class="text-[10px] text-slate-400 font-bold"> /20</span>
                </span>
              </div>
            </div>

            <!-- Niveles de logro -->
            <div class="rounded-2xl border border-slate-300/60 dark:border-slate-800 bg-white dark:bg-slate-900 p-5 shadow-sm">
              <div class="flex items-center justify-between gap-3 mb-1">
                <h3 class="text-sm font-black text-slate-800 dark:text-white flex items-center gap-2">
                  <span class="w-1.5 h-5 rounded-full bg-amber-500"></span>
                  Niveles de logro
                </h3>
                <span class="text-[10px] font-bold text-slate-400 dark:text-slate-500">CNEB</span>
              </div>
              <p class="text-[11px] font-semibold text-slate-400 dark:text-slate-500 mb-5">Distribución del último intento de cada estudiante.</p>

              <div class="flex h-3.5 rounded-full overflow-hidden bg-slate-100 dark:bg-slate-800">
                <div
                  v-for="nivel in nivelesAcademicos"
                  :key="nivel.key"
                  class="h-full bg-gradient-to-r transition-all duration-1000 first:rounded-l-full last:rounded-r-full"
                  :class="nivel.bar"
                  :style="{ width: `${nivel.pct}%` }"
                  :title="`${nivel.label}: ${nivel.count} (${nivel.pct}%)`"
                ></div>
              </div>

              <div class="mt-4 space-y-3">
                <div v-for="nivel in nivelesAcademicos" :key="nivel.key" class="flex items-center justify-between gap-3">
                  <span class="flex items-center gap-1.5 text-[11px] font-bold text-slate-600 dark:text-slate-300">
                    <span class="w-2 h-2 rounded-full" :class="nivel.dot"></span>
                    {{ nivel.label }}
                  </span>
                  <span class="text-[11px] font-black text-slate-800 dark:text-white tabular-nums">
                    {{ nivel.count }} <span class="text-slate-400 dark:text-slate-500 font-bold">({{ nivel.pct }}%)</span>
                  </span>
                </div>
              </div>

              <div class="mt-5 pt-4 border-t border-slate-100 dark:border-slate-800 flex items-center justify-between">
                <span class="text-[10px] font-black uppercase tracking-widest text-slate-400 dark:text-slate-500">Total clasificados</span>
                <span class="text-lg font-black text-slate-800 dark:text-white tabular-nums">{{ academico.distribucion_niveles.total }}</span>
              </div>
            </div>

            <!-- Dominio de desempeños -->
            <div class="rounded-2xl border border-slate-300/60 dark:border-slate-800 bg-white dark:bg-slate-900 p-5 shadow-sm">
              <div class="flex items-start justify-between gap-3 mb-1">
                <h3 class="text-sm font-black text-slate-800 dark:text-white flex items-center gap-2">
                  <span class="w-1.5 h-5 rounded-full bg-indigo-500"></span>
                  Dominio de desempeños
                </h3>
                <div class="inline-flex items-center gap-1 p-0.5 rounded-lg bg-slate-100 dark:bg-slate-800 border border-slate-200 dark:border-slate-700 shrink-0">
                  <button
                    type="button"
                    class="px-2 py-1 rounded-md text-[9px] font-black uppercase tracking-wide transition-colors cursor-pointer"
                    :class="areaAcademica === 'comunicacion' ? 'bg-white dark:bg-slate-900 text-teal-600 dark:text-teal-400 shadow-sm' : 'text-slate-400 hover:text-slate-600 dark:hover:text-slate-300'"
                    @click="areaAcademica = 'comunicacion'"
                  >Com.</button>
                  <button
                    type="button"
                    class="px-2 py-1 rounded-md text-[9px] font-black uppercase tracking-wide transition-colors cursor-pointer"
                    :class="areaAcademica === 'matematica' ? 'bg-white dark:bg-slate-900 text-indigo-600 dark:text-indigo-400 shadow-sm' : 'text-slate-400 hover:text-slate-600 dark:hover:text-slate-300'"
                    @click="areaAcademica = 'matematica'"
                  >Mat.</button>
                </div>
              </div>
              <p class="text-[11px] font-semibold text-slate-400 dark:text-slate-500 mb-5">Desempeños con menor dominio acumulado.</p>

              <div v-if="dominioSeleccionado.length" class="space-y-3.5">
                <div v-for="d in dominioSeleccionado" :key="d.desempeno_codigo">
                  <div class="flex items-start justify-between gap-3 mb-1">
                    <p class="text-[10px] font-bold text-slate-600 dark:text-slate-300 leading-snug line-clamp-2" :title="d.desempeno_descripcion ?? ''">
                      {{ d.desempeno_descripcion || `Desempeño ${d.desempeno_codigo}` }}
                    </p>
                    <span class="text-[11px] font-black text-slate-800 dark:text-white tabular-nums shrink-0">{{ d.porcentaje }}%</span>
                  </div>
                  <div class="h-1.5 rounded-full bg-slate-100 dark:bg-slate-800 overflow-hidden">
                    <div
                      class="h-full rounded-full bg-gradient-to-r transition-all duration-1000"
                      :class="d.porcentaje >= 70 ? 'from-emerald-400 to-teal-500' : d.porcentaje >= 40 ? 'from-amber-400 to-orange-500' : 'from-rose-400 to-red-500'"
                      :style="{ width: `${d.porcentaje}%` }"
                    ></div>
                  </div>
                </div>
              </div>
              <div v-else class="py-10 text-center text-[11px] font-bold text-slate-400 dark:text-slate-500">
                Aún no hay respuestas calificadas en esta área.
              </div>
            </div>
          </div>
        </section>

        <!-- ── Explorador territorial ──────────────────────────────────────── -->
        <section v-if="puedeVerTerritorio" class="space-y-4">
          <div class="flex flex-col sm:flex-row sm:items-end justify-between gap-3">
            <div class="flex items-start gap-3">
              <div class="w-10 h-10 rounded-xl bg-sky-50 dark:bg-sky-500/10 border border-sky-100 dark:border-sky-500/20 flex items-center justify-center text-sky-600 dark:text-sky-400 shrink-0">
                <MapIcon class="w-5 h-5" />
              </div>
              <div>
                <h2 class="text-lg md:text-xl font-black text-slate-800 dark:text-white leading-tight">Explorador territorial</h2>
                <p class="text-[11px] font-semibold text-slate-400 dark:text-slate-500 mt-0.5">Compara cobertura y estudiantes por provincia, UGEL o institución.</p>
              </div>
            </div>

            <div class="inline-flex items-center gap-1 p-1 rounded-xl bg-slate-100 dark:bg-slate-800/60 border border-slate-300 dark:border-slate-700 self-start shrink-0">
              <button
                type="button"
                class="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-lg text-[11px] font-bold transition-colors cursor-pointer"
                :class="vistaDistribucion === 'graficos' ? 'bg-white dark:bg-slate-700 text-slate-900 dark:text-white shadow-sm' : 'text-slate-500 dark:text-slate-400 hover:text-slate-700 dark:hover:text-slate-200'"
                @click="vistaDistribucion = 'graficos'"
              >
                <BarChart3 class="w-3.5 h-3.5" />
                Gráficos
              </button>
              <button
                type="button"
                class="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-lg text-[11px] font-bold transition-colors cursor-pointer"
                :class="vistaDistribucion === 'mapa' ? 'bg-white dark:bg-slate-700 text-slate-900 dark:text-white shadow-sm' : 'text-slate-500 dark:text-slate-400 hover:text-slate-700 dark:hover:text-slate-200'"
                @click="vistaDistribucion = 'mapa'"
              >
                <MapIcon class="w-3.5 h-3.5" />
                Mapa
              </button>
            </div>
          </div>

          <div v-if="errorDist" class="rounded-2xl border border-red-200 dark:border-red-500/30 bg-red-50 dark:bg-red-500/10 p-4 flex flex-col sm:flex-row sm:items-center justify-between gap-3">
            <span class="flex items-center gap-2 text-xs font-bold text-red-600 dark:text-red-400">
              <AlertTriangle class="w-4 h-4 shrink-0" /> {{ errorDist }}
            </span>
            <button type="button" class="px-3 py-1.5 rounded-xl bg-red-100 dark:bg-red-500/20 text-red-700 dark:text-red-300 text-[11px] font-bold hover:bg-red-200 dark:hover:bg-red-500/30 transition-colors cursor-pointer" @click="fetchDistribucion">Reintentar</button>
          </div>

          <div v-else-if="loadingDist && !distribucion" class="grid grid-cols-1 lg:grid-cols-2 gap-4">
            <div v-for="n in 2" :key="n" class="h-80 rounded-2xl bg-white dark:bg-slate-900 border border-slate-300/60 dark:border-slate-800 animate-pulse"></div>
          </div>

          <div v-else-if="distribucion && vistaDistribucion === 'graficos'" class="grid grid-cols-1 lg:grid-cols-2 gap-4 items-start">
            <div class="rounded-2xl border border-slate-300/60 dark:border-slate-800 bg-white dark:bg-slate-900 p-5 shadow-sm">
              <div class="flex flex-col min-[440px]:flex-row min-[440px]:items-start justify-between gap-3 mb-4">
                <div class="flex items-center gap-2.5 min-w-0">
                  <div class="w-9 h-9 rounded-lg bg-teal-50 dark:bg-teal-500/10 border border-teal-100 dark:border-teal-500/20 flex items-center justify-center text-teal-600 dark:text-teal-400 shrink-0">
                    <MapPin class="w-4.5 h-4.5" />
                  </div>
                  <div class="min-w-0">
                    <h3 class="text-sm font-black text-slate-800 dark:text-white leading-tight">{{ avanceTitulo }}</h3>
                    <p class="text-[10px] font-semibold text-slate-400 dark:text-slate-500">{{ avanceSubtitulo }}</p>
                  </div>
                </div>
                <div class="text-left min-[440px]:text-right shrink-0">
                  <p class="text-2xl font-black text-teal-600 dark:text-teal-400 leading-none tabular-nums">{{ avanceGlobalPct }}%</p>
                  <p class="text-[9px] font-black text-slate-400 dark:text-slate-500 uppercase tracking-wider mt-1">Avance global</p>
                </div>
              </div>

              <AvanceChart v-if="avanceItems.length" :items="avanceItems" />

              <div v-else class="flex flex-col items-center justify-center text-center px-6 py-12">
                <School class="w-8 h-8 text-slate-300 dark:text-slate-600 mb-3" />
                <p class="text-[11px] font-black text-slate-400 dark:text-slate-500 uppercase tracking-widest">Sin asignaciones</p>
                <p class="text-[10px] font-semibold text-slate-400 dark:text-slate-500 mt-1">Cuando se asignen evaluaciones, el avance aparecerá aquí.</p>
              </div>

              <div class="grid grid-cols-2 gap-2 mt-4">
                <div class="rounded-xl bg-slate-50 dark:bg-slate-800/40 border border-slate-200 dark:border-slate-700/50 p-3">
                  <p class="text-[9px] font-black text-slate-400 dark:text-slate-500 uppercase tracking-wider mb-1">Asignaciones</p>
                  <p class="text-lg font-black text-slate-800 dark:text-white leading-none tabular-nums">{{ distribucion.totales.asignaciones }}</p>
                </div>
                <div class="rounded-xl bg-teal-50/60 dark:bg-teal-500/10 border border-teal-100 dark:border-teal-500/20 p-3">
                  <p class="text-[9px] font-black text-teal-600 dark:text-teal-400 uppercase tracking-wider mb-1">Completadas</p>
                  <p class="text-lg font-black text-teal-600 dark:text-teal-400 leading-none tabular-nums">{{ distribucion.totales.completados }}</p>
                </div>
              </div>
            </div>

            <div class="rounded-2xl border border-slate-300/60 dark:border-slate-800 bg-white dark:bg-slate-900 p-5 shadow-sm">
              <div class="flex flex-col min-[440px]:flex-row min-[440px]:items-start justify-between gap-3 mb-4">
                <div class="flex items-center gap-2.5 min-w-0">
                  <div class="w-9 h-9 rounded-lg bg-indigo-50 dark:bg-indigo-500/10 border border-indigo-100 dark:border-indigo-500/20 flex items-center justify-center text-indigo-600 dark:text-indigo-400 shrink-0">
                    <GraduationCap class="w-4.5 h-4.5" />
                  </div>
                  <div class="min-w-0">
                    <h3 class="text-sm font-black text-slate-800 dark:text-white leading-tight">Estudiantes por institución</h3>
                    <p class="text-[10px] font-semibold text-slate-400 dark:text-slate-500">Estudiantes activos registrados en cada IE.</p>
                  </div>
                </div>
                <div class="text-left min-[440px]:text-right shrink-0">
                  <p class="text-2xl font-black text-indigo-600 dark:text-indigo-400 leading-none tabular-nums">{{ distribucion.totales.estudiantes }}</p>
                  <p class="text-[9px] font-black text-slate-400 dark:text-slate-500 uppercase tracking-wider mt-1">Estudiantes</p>
                </div>
              </div>

              <EstudiantesTreemap v-if="distribucion.estudiantes_por_institucion.length" :items="distribucion.estudiantes_por_institucion" />

              <div v-else class="flex flex-col items-center justify-center text-center px-6 py-12">
                <GraduationCap class="w-8 h-8 text-slate-300 dark:text-slate-600 mb-3" />
                <p class="text-[11px] font-black text-slate-400 dark:text-slate-500 uppercase tracking-widest">Sin estudiantes</p>
                <p class="text-[10px] font-semibold text-slate-400 dark:text-slate-500 mt-1">Aún no hay estudiantes activos registrados en este ámbito.</p>
              </div>

              <div class="mt-4 flex items-center justify-between gap-3 rounded-xl bg-slate-50 dark:bg-slate-800/30 border border-slate-200 dark:border-slate-700/50 px-3 py-2.5">
                <div class="flex items-center gap-2 text-[10px] font-bold text-slate-500 dark:text-slate-400">
                  <Building2 class="w-3.5 h-3.5 text-indigo-500" />
                  {{ plural(institucionesConEstudiantes, 'institución con estudiantes', 'instituciones con estudiantes') }}
                </div>
                <span class="text-[9px] font-black uppercase tracking-wider text-slate-400 dark:text-slate-500">Área = estudiantes</span>
              </div>
            </div>
          </div>

          <div v-else-if="distribucion" class="grid grid-cols-1 xl:grid-cols-3 gap-4 items-start">
            <div class="xl:col-span-2 rounded-2xl border border-slate-300/60 dark:border-slate-800 bg-white dark:bg-slate-900 p-5 shadow-sm">
              <div class="flex flex-col sm:flex-row sm:items-start justify-between gap-3 mb-4">
                <div class="flex items-center gap-2.5 min-w-0">
                  <div class="w-9 h-9 rounded-lg bg-teal-50 dark:bg-teal-500/10 border border-teal-100 dark:border-teal-500/20 flex items-center justify-center text-teal-600 dark:text-teal-400 shrink-0">
                    <MapIcon class="w-4.5 h-4.5" />
                  </div>
                  <div class="min-w-0">
                    <h3 class="text-sm font-black text-slate-800 dark:text-white leading-tight">{{ mapaTitulo }}</h3>
                    <p class="text-[10px] font-semibold text-slate-400 dark:text-slate-500">{{ mapaSubtitulo }}</p>
                  </div>
                </div>

                <div class="inline-flex items-center gap-1 p-1 rounded-xl bg-slate-100 dark:bg-slate-800/60 border border-slate-300 dark:border-slate-700 self-start shrink-0">
                  <button
                    type="button"
                    class="px-2.5 py-1 rounded-md text-[10px] font-bold transition-colors cursor-pointer"
                    :class="mapaMetrica === 'avance' ? 'bg-white dark:bg-slate-700 text-slate-900 dark:text-white shadow-sm' : 'text-slate-500 dark:text-slate-400 hover:text-slate-700 dark:hover:text-slate-200'"
                    @click="mapaMetrica = 'avance'"
                  >Avance</button>
                  <button
                    type="button"
                    class="px-2.5 py-1 rounded-md text-[10px] font-bold transition-colors cursor-pointer"
                    :class="mapaMetrica === 'estudiantes' ? 'bg-white dark:bg-slate-700 text-slate-900 dark:text-white shadow-sm' : 'text-slate-500 dark:text-slate-400 hover:text-slate-700 dark:hover:text-slate-200'"
                    @click="mapaMetrica = 'estudiantes'"
                  >Estudiantes</button>
                </div>
              </div>

              <MapaProvincias
                :avance="distribucion.avance_por_ugel"
                :estudiantes="distribucion.estudiantes_por_institucion"
                :metrica="mapaMetrica"
                :seleccionada="provinciaActiva"
                @select="provinciaSeleccionada = $event"
              />

              <p class="mt-3 text-[10px] font-semibold text-slate-400 dark:text-slate-500 flex items-center gap-1.5">
                <MapPin class="w-3 h-3" />
                Haz clic en una provincia para ver su detalle.
              </p>
            </div>

            <div class="rounded-2xl border border-slate-300/60 dark:border-slate-800 bg-white dark:bg-slate-900 p-5 shadow-sm">
              <template v-if="detalleProvincia">
                <div class="flex items-center gap-2.5 mb-4">
                  <div class="w-9 h-9 rounded-lg bg-indigo-50 dark:bg-indigo-500/10 border border-indigo-100 dark:border-indigo-500/20 flex items-center justify-center text-indigo-600 dark:text-indigo-400 shrink-0">
                    <MapPin class="w-4.5 h-4.5" />
                  </div>
                  <div class="min-w-0">
                    <h3 class="text-sm font-black text-slate-800 dark:text-white leading-tight truncate">{{ detalleProvincia.nombre }}</h3>
                    <p class="text-[10px] font-semibold text-slate-400 dark:text-slate-500 truncate">{{ detalleProvincia.ugelLabel }}</p>
                  </div>
                </div>

                <div class="rounded-xl bg-slate-50 dark:bg-slate-800/40 border border-slate-200 dark:border-slate-700/50 p-4 mb-4">
                  <template v-if="mapaMetrica === 'avance'">
                    <div class="flex items-end justify-between gap-3 mb-2">
                      <div>
                        <p class="text-[9px] font-black text-slate-400 dark:text-slate-500 uppercase tracking-wider mb-1">Avance de evaluaciones</p>
                        <p class="text-3xl font-black text-teal-600 dark:text-teal-400 leading-none tabular-nums">{{ detalleProvincia.avancePct }}%</p>
                      </div>
                      <p class="text-[10px] font-bold text-slate-400 dark:text-slate-500 shrink-0">{{ detalleProvincia.completados }} / {{ detalleProvincia.asignaciones }}</p>
                    </div>
                    <div class="h-1.5 w-full rounded-full bg-slate-200 dark:bg-slate-700/60 overflow-hidden">
                      <div class="h-full rounded-full bg-gradient-to-r from-teal-400 to-emerald-500 transition-all duration-700" :style="{ width: `${detalleProvincia.avancePct}%` }"></div>
                    </div>
                  </template>

                  <template v-else>
                    <p class="text-[9px] font-black text-slate-400 dark:text-slate-500 uppercase tracking-wider mb-1">Estudiantes registrados</p>
                    <p class="text-3xl font-black text-indigo-600 dark:text-indigo-400 leading-none tabular-nums">{{ detalleProvincia.estudiantes }}</p>
                    <p class="text-[10px] font-semibold text-slate-400 dark:text-slate-500 mt-1.5">{{ plural(detalleProvincia.instituciones, 'institución con estudiantes', 'instituciones con estudiantes') }}</p>
                  </template>
                </div>

                <div class="grid grid-cols-2 gap-2 mb-4">
                  <div class="rounded-xl bg-slate-50 dark:bg-slate-800/40 border border-slate-200 dark:border-slate-700/50 p-2.5">
                    <p class="text-[9px] font-black text-slate-400 dark:text-slate-500 uppercase tracking-wider mb-1">Asignaciones</p>
                    <p class="text-base font-black text-slate-800 dark:text-white leading-none tabular-nums">{{ detalleProvincia.asignaciones }}</p>
                  </div>
                  <div class="rounded-xl bg-teal-50/60 dark:bg-teal-500/10 border border-teal-100 dark:border-teal-500/20 p-2.5">
                    <p class="text-[9px] font-black text-teal-600 dark:text-teal-400 uppercase tracking-wider mb-1">Completadas</p>
                    <p class="text-base font-black text-teal-600 dark:text-teal-400 leading-none tabular-nums">{{ detalleProvincia.completados }}</p>
                  </div>
                  <div class="rounded-xl bg-indigo-50/60 dark:bg-indigo-500/10 border border-indigo-100 dark:border-indigo-500/20 p-2.5">
                    <p class="text-[9px] font-black text-indigo-600 dark:text-indigo-400 uppercase tracking-wider mb-1">Estudiantes</p>
                    <p class="text-base font-black text-indigo-600 dark:text-indigo-400 leading-none tabular-nums">{{ detalleProvincia.estudiantes }}</p>
                  </div>
                  <div class="rounded-xl bg-slate-50 dark:bg-slate-800/40 border border-slate-200 dark:border-slate-700/50 p-2.5">
                    <p class="text-[9px] font-black text-slate-400 dark:text-slate-500 uppercase tracking-wider mb-1">Instituciones</p>
                    <p class="text-base font-black text-slate-800 dark:text-white leading-none tabular-nums">{{ detalleProvincia.instituciones }}</p>
                  </div>
                </div>

                <div>
                  <h4 class="text-[9px] font-black text-slate-400 dark:text-slate-500 uppercase tracking-wider mb-2">Instituciones con más estudiantes</h4>
                  <ul v-if="detalleProvincia.topInstituciones.length" class="space-y-1.5">
                    <li v-for="ie in detalleProvincia.topInstituciones" :key="ie.id" class="flex items-center justify-between gap-3 rounded-lg px-1.5 py-1 hover:bg-slate-50 dark:hover:bg-slate-800/50 transition-colors">
                      <span class="text-[10px] font-bold text-slate-600 dark:text-slate-300 truncate">{{ ie.nombre }}</span>
                      <span class="text-[10px] font-black text-indigo-600 dark:text-indigo-400 shrink-0 tabular-nums">{{ ie.estudiantes }}</span>
                    </li>
                  </ul>
                  <p v-else class="text-[10px] font-semibold text-slate-400 dark:text-slate-500">Sin estudiantes registrados en esta provincia.</p>
                </div>
              </template>

              <div v-else class="flex flex-col items-center justify-center text-center px-4 py-16">
                <MapPin class="w-8 h-8 text-slate-300 dark:text-slate-600 mb-3" />
                <p class="text-[11px] font-black text-slate-400 dark:text-slate-500 uppercase tracking-widest">Sin provincia</p>
                <p class="text-[10px] font-semibold text-slate-400 dark:text-slate-500 mt-1">Selecciona una provincia en el mapa para ver su detalle.</p>
              </div>
            </div>
          </div>
        </section>
      </template>
    </main>

    <Footer />
  </div>
</template>
