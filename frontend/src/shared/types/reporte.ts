export type TipoReporte =
  | 'falla_tecnica'
  | 'problema_examen'
  | 'acceso_cuenta'
  | 'sugerencia'
  | 'otro'

export type SeveridadReporte = 'baja' | 'media' | 'alta'

export type EstadoReporte = 'pendiente' | 'en_revision' | 'resuelto' | 'descartado'

export interface ReporteAdjunto {
  id: number
  nombre_original: string
  mime: string
  tamano: number
  fecha_creacion: string
}

export interface Reporte {
  id: number
  tipo: TipoReporte
  severidad: SeveridadReporte
  asunto: string
  descripcion: string
  contacto: string | null
  ruta: string | null
  navegador: string | null
  estado: EstadoReporte
  respuesta: string | null
  atendido_por_nombre: string | null
  fecha_atencion: string | null
  reportante_nombre: string | null
  reportante_identificador: string | null
  reportante_rol: string | null
  ie_nombre: string | null
  ugel_nombre: string | null
  adjuntos: ReporteAdjunto[]
  fecha_creacion: string
  fecha_actualizacion: string
}

export interface ReporteCreatePayload {
  tipo: TipoReporte
  severidad: SeveridadReporte
  asunto: string
  descripcion: string
  contacto?: string | null
  ruta?: string | null
  navegador?: string | null
}

export interface ReporteUpdatePayload {
  estado?: EstadoReporte
  respuesta?: string | null
}

export interface ReporteFiltros {
  page?: number
  size?: number
  q?: string
  estado?: EstadoReporte
  tipo?: TipoReporte
  severidad?: SeveridadReporte
  rol?: string
  fecha_desde?: string
  fecha_hasta?: string
}

export interface ReporteResumen {
  total: number
  pendientes: number
  en_revision: number
  resueltos: number
  descartados: number
  ultimas_24h: number
}
