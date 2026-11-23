export interface AvanceItem {
  id: number
  nombre: string
  ugel?: string | null
  provincia?: string | null
  asignaciones: number
  completados: number
  avance_pct: number
}

export interface EstudianteItem {
  id: number
  nombre: string
  ugel?: string | null
  provincia?: string | null
  estudiantes: number
}

export interface DistribucionData {
  rol: string
  avance_por_ugel: AvanceItem[]
  avance_por_institucion: AvanceItem[]
  estudiantes_por_institucion: EstudianteItem[]
  totales: {
    asignaciones: number
    completados: number
    estudiantes: number
    instituciones: number
  }
}

export interface PromedioArea {
  evaluados: number
  puntaje_promedio: number | null
  nota_promedio: number | null
  nivel_cneb: string | null
}

export interface DominioDesempeno {
  desempeno_codigo: string
  desempeno_descripcion: string | null
  total_preguntas: number
  correctas: number
  porcentaje: number
  nivel_cneb: string | null
}

export interface AcademicoData {
  rol: string
  total_evaluados: number
  promedios: {
    general: PromedioArea
    comunicacion: PromedioArea
    matematica: PromedioArea
  }
  distribucion_niveles: {
    pre_inicio: number
    inicio: number
    proceso: number
    satisfactorio: number
    total: number
  }
  dominio_desempenos: {
    comunicacion: DominioDesempeno[]
    matematica: DominioDesempeno[]
  }
}

export type PanelAlcanceTipo = 'dre' | 'ugel' | 'ie' | 'docente'

export interface PanelAlcance {
  tipo: PanelAlcanceTipo
  etiqueta: string
  nombre: string
  contexto: string
}

export interface PanelResumen {
  examenes: number
  examenes_lectura: number
  examenes_matematica: number
  asignaciones: number
  asignaciones_lectura: number
  asignaciones_matematica: number
  completados: number
  en_progreso: number
  sin_iniciar: number
  avance_pct: number
  estudiantes: number
  docentes: number
  instituciones: number
  ugeles: number
}

export interface PanelEstados {
  completadas: number
  en_progreso: number
  sin_iniciar: number
  total: number
}

export interface TendenciaPunto {
  periodo: string
  etiqueta: string
  lectura: number
  matematica: number
  total: number
}

export interface CoberturaItem {
  id: number
  nombre: string
  detalle: string | null
  instituciones: number
  docentes: number
  estudiantes: number
  examenes: number | null
  asignaciones: number
  completados: number
  participantes: number | null
  nota_promedio: number | null
  area: string | null
  avance_pct: number
  estado: 'avanzado' | 'en_proceso' | 'inicial' | 'sin_actividad'
}

export interface PanelData {
  rol: string
  alcance: PanelAlcance
  generado_en: string
  resumen: PanelResumen
  estados: PanelEstados
  tendencia: TendenciaPunto[]
  cobertura: {
    titulo: string
    subtitulo: string
    items: CoberturaItem[]
  }
  areas: {
    lectura: { examenes: number; asignaciones: number }
    matematica: { examenes: number; asignaciones: number }
  }
  recientes: Array<{
    id: number
    titulo: string
    grado: string
    area: 'lectura' | 'matematica'
    fecha: string | null
  }>
}

export type MetricaMapa = 'avance' | 'estudiantes'

export interface ProvinciaStats {
  nombre: string
  asignaciones: number
  completados: number
  estudiantes: number
  avancePct: number
  enAlcance: boolean
}
