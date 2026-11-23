import axios from 'axios';
import type {
  Grado,
  DesempenoItem,
  NivelLogro,
  GenerarPreguntasRequest,
  GenerarExamenResponse,
  Capacidad,
  Docente,
  Provincia,
  Distrito,
  FilesMetadata
} from '../types';
import type {
  SesionAcceso,
  SesionesFiltros,
  ReporteSesiones,
  ResumenMonitoreo,
  EstadisticasMonitoreo,
} from '../types/monitoreo';
import type {
  Reporte,
  ReporteAdjunto,
  ReporteCreatePayload,
  ReporteFiltros,
  ReporteResumen,
  ReporteUpdatePayload,
} from '../types/reporte';

export const API_BASE_URL = import.meta.env.VITE_API_URL || (import.meta.env.PROD ? '/api' : 'http://localhost:8000/api');

export const apiClient = axios.create({
  baseURL: API_BASE_URL,
  headers: {
    'Content-Type': 'application/json',
  },
  timeout: 120000, // 2 minutes
});

// Add auth interceptor
apiClient.interceptors.request.use((config) => {
  const token = localStorage.getItem('token');
  if (token) {
    config.headers.Authorization = `Bearer ${token}`;
    document.cookie = '_logged_in_=1; path=/; SameSite=Lax';
  }
  return config;
});

// Token expirado o sesión revocada en el servidor: limpiar y volver al login.
apiClient.interceptors.response.use(
  (response) => response,
  (error) => {
    if (error.response?.status === 401) {
      const requestUrl: string = error.config?.url ?? '';
      // El logout es best-effort; no debe provocar otra redirección.
      if (!requestUrl.includes('/auth/logout')) {
        localStorage.removeItem('token');
        document.cookie = '_logged_in_=; expires=Thu, 01 Jan 1970 00:00:00 UTC; path=/';
        const path = window.location.pathname;
        if (path !== '/login' && path !== '/registro') {
          window.location.assign('/login');
        }
      }
    }
    return Promise.reject(error);
  }
);

export const desempenosService = {
  /**
   * Obtiene todos los grados disponibles
   */
  async getGrados(): Promise<Grado[]> {
    const response = await apiClient.get<Grado[]>('/lectosistem/grados');
    return response.data;
  },

  /**
   * Obtiene los desempeños de un grado específico
   */
  async getDesempenosPorGrado(
    gradoId: number, 
    tipoCapacidad?: string
  ): Promise<DesempenoItem[]> {
    const params = tipoCapacidad ? { tipo_capacidad: tipoCapacidad } : {};
    const response = await apiClient.get<DesempenoItem[]>(
      `/lectosistem/grados/${gradoId}/desempenos`,
      { params }
    );
    return response.data;
  },

  /**
   * Obtiene los niveles de logro disponibles
   */
  async getNivelesLogro(): Promise<{ niveles: NivelLogro[] }> {
    const response = await apiClient.get<{ niveles: NivelLogro[] }>('/lectosistem/niveles-logro');
    return response.data;
  },

  /**
   * Obtiene las capacidades disponibles
   */
  async getCapacidades(): Promise<Capacidad[]> {
    const response = await apiClient.get<Capacidad[]>('/lectosistem/capacidades');
    return response.data;
  },

  /**
   * Sube uno o más archivos PDF/Word y extrae el texto
   */
  async uploadTextoBase(files: File[]): Promise<FilesMetadata & {
    texto: string;
    total_archivos: number;
  }> {
    const formData = new FormData();
    files.forEach((file) => {
      formData.append('files', file);
    });
    
    const response = await apiClient.post(
      '/lectosistem/upload-texto',
      formData,
      {
        headers: {
          'Content-Type': 'multipart/form-data',
        },
        // La extracción/OCR de PDFs escaneados puede tardar; el timeout debe
        // superar el de nginx (300s) para que llegue el error real del servidor.
        timeout: 310000,
      }
    );
    return response.data;
  },

  /**
   * Genera un examen basado en desempeños
   */
  async generarPreguntas(request: GenerarPreguntasRequest): Promise<GenerarExamenResponse> {
    const response = await apiClient.post<GenerarExamenResponse>(
      '/lectosistem/generar',
      request
    );
    return response.data;
  },

  /**
   * Descarga el examen en formato Word
   */
  async descargarWord(examen: object, grado: string): Promise<void> {
    const response = await apiClient.post(
      '/lectosistem/descargar-word',
      { examen, grado },
      { responseType: 'blob' }
    );
    
    // Crear blob y descargar
    const blob = new Blob([response.data], { 
      type: 'application/vnd.openxmlformats-officedocument.wordprocessingml.document' 
    });
    const url = window.URL.createObjectURL(blob);
    const link = document.createElement('a');
    link.href = url;
    
    // Obtener nombre del archivo del header o usar default
    const contentDisposition = response.headers['content-disposition'];
    let filename = 'examen.docx';
    if (contentDisposition) {
      const filenameMatch = contentDisposition.match(/filename="([^"]+)"/) || contentDisposition.match(/filename=([^\s;]+)/);
      if (filenameMatch) {
        filename = filenameMatch[1];
      }
    }
    
    link.setAttribute('download', filename);
    document.body.appendChild(link);
    link.click();
    document.body.removeChild(link);
    window.URL.revokeObjectURL(url);
  },
};

export const adminService = {
  // --- Grados ---
  async getGrados(): Promise<Grado[]> {
    const response = await apiClient.get<Grado[]>('/admin/grados');
    return response.data;
  },
  async createGrado(grado: any): Promise<Grado> {
    const response = await apiClient.post<Grado>('/admin/grados', grado);
    return response.data;
  },
  async updateGrado(id: number, grado: any): Promise<Grado> {
    const response = await apiClient.put<Grado>(`/admin/grados/${id}`, grado);
    return response.data;
  },
  async deleteGrado(id: number): Promise<void> {
    await apiClient.delete(`/admin/grados/${id}`);
  },

  // --- Capacidades ---
  async getCapacidades(): Promise<Capacidad[]> {
    const response = await apiClient.get<Capacidad[]>('/lectosistem/capacidades'); // Reusing existing or could use /admin if implemented there
    return response.data;
  },
  async createCapacidad(capacidad: any): Promise<Capacidad> {
    const response = await apiClient.post<Capacidad>('/admin/capacidades', capacidad);
    return response.data;
  },
  async updateCapacidad(id: number, capacidad: any): Promise<Capacidad> {
    const response = await apiClient.put<Capacidad>(`/admin/capacidades/${id}`, capacidad);
    return response.data;
  },
  async deleteCapacidad(id: number): Promise<void> {
    await apiClient.delete(`/admin/capacidades/${id}`);
  },

  // --- Desempeños ---
  async getDesempenos(gradoId: number): Promise<DesempenoItem[]> {
    // Reusing the existing filter endpoint but typically admin might want all. 
    // For now, let's filter by grado as it makes sense for UI.
    return desempenosService.getDesempenosPorGrado(gradoId);
  },
  async createDesempeno(desempeno: any): Promise<DesempenoItem> {
    const response = await apiClient.post<DesempenoItem>('/admin/desempenos', desempeno);
    return response.data;
  },
  async updateDesempeno(id: number, desempeno: any): Promise<DesempenoItem> {
    const response = await apiClient.put<DesempenoItem>(`/admin/desempenos/${id}`, desempeno);
    return response.data;
  },
  async deleteDesempeno(id: number): Promise<void> {
    await apiClient.delete(`/admin/desempenos/${id}`);
  },
};

// =============================================================================
// SERVICIO DE MATEMÁTICA (MatSistem)
// =============================================================================

import type {
  CompetenciaMatematica,
  CapacidadMatConCompetencia,
  DesempenoMatCompleto,
  GradoMatematica,
  NivelLogroMatematica,
  EstandarMatematica,
  CurriculoMatematica
} from '../types/matematica';

export const matematicaService = {
  /**
   * Obtiene todos los grados disponibles para Matemática
   */
  async getGrados(): Promise<GradoMatematica[]> {
    const response = await apiClient.get<GradoMatematica[]>('/matsistem/grados');
    return response.data;
  },

  /**
   * Obtiene las 4 competencias matemáticas
   */
  async getCompetencias(): Promise<CompetenciaMatematica[]> {
    const response = await apiClient.get<CompetenciaMatematica[]>('/matsistem/competencias');
    return response.data;
  },

  /**
   * Obtiene una competencia específica
   */
  async getCompetencia(competenciaId: number): Promise<CompetenciaMatematica> {
    const response = await apiClient.get<CompetenciaMatematica>(`/matsistem/competencias/${competenciaId}`);
    return response.data;
  },

  /**
   * Obtiene las capacidades matemáticas, opcionalmente filtradas por competencia
   */
  async getCapacidades(competenciaId?: number): Promise<CapacidadMatConCompetencia[]> {
    const params = competenciaId ? { competencia_id: competenciaId } : {};
    const response = await apiClient.get<CapacidadMatConCompetencia[]>('/matsistem/capacidades', { params });
    return response.data;
  },

  /**
   * Obtiene las capacidades de una competencia específica
   */
  async getCapacidadesPorCompetencia(competenciaId: number): Promise<CapacidadMatConCompetencia[]> {
    const response = await apiClient.get<CapacidadMatConCompetencia[]>(
      `/matsistem/competencias/${competenciaId}/capacidades`
    );
    return response.data;
  },

  /**
   * Obtiene los desempeños matemáticos con filtros opcionales
   */
  async getDesempenos(
    gradoId?: number,
    competenciaId?: number,
    capacidadId?: number
  ): Promise<DesempenoMatCompleto[]> {
    const params: Record<string, number> = {};
    if (gradoId) params.grado_id = gradoId;
    if (competenciaId) params.competencia_id = competenciaId;
    if (capacidadId) params.capacidad_id = capacidadId;
    
    const response = await apiClient.get<DesempenoMatCompleto[]>('/matsistem/desempenos', { params });
    return response.data;
  },

  /**
   * Obtiene los desempeños de un grado específico
   */
  async getDesempenosPorGrado(
    gradoId: number,
    competenciaId?: number
  ): Promise<DesempenoMatCompleto[]> {
    const params = competenciaId ? { competencia_id: competenciaId } : {};
    const response = await apiClient.get<DesempenoMatCompleto[]>(
      `/matsistem/grados/${gradoId}/desempenos`,
      { params }
    );
    return response.data;
  },

  /**
   * Obtiene los desempeños de un grado y competencia específicos
   */
  async getDesempenosPorGradoYCompetencia(
    gradoId: number,
    competenciaId: number
  ): Promise<DesempenoMatCompleto[]> {
    const response = await apiClient.get<DesempenoMatCompleto[]>(
      `/matsistem/grados/${gradoId}/competencias/${competenciaId}/desempenos`
    );
    return response.data;
  },

  /**
   * Obtiene el estándar para un grado y competencia
   */
  async getEstandar(gradoId: number, competenciaId: number): Promise<EstandarMatematica | null> {
    const response = await apiClient.get<EstandarMatematica | null>(
      `/matsistem/grados/${gradoId}/competencias/${competenciaId}/estandar`
    );
    return response.data;
  },

  /**
   * Obtiene el currículo completo para un grado y competencia
   */
  async getCurriculo(gradoId: number, competenciaId: number): Promise<CurriculoMatematica> {
    const response = await apiClient.get<CurriculoMatematica>(
      `/matsistem/grados/${gradoId}/competencias/${competenciaId}/curriculo`
    );
    return response.data;
  },

  /**
   * Crea un nuevo desempeño matemático
   */
  async createDesempeno(data: { codigo: string; descripcion: string; grado_id: number; capacidad_id: number }) {
    const response = await apiClient.post('/matsistem/desempenos', data);
    return response.data;
  },

  /**
   * Actualiza un desempeño matemático
   */
  async updateDesempeno(id: number, data: Partial<{ codigo: string; descripcion: string; grado_id: number; capacidad_id: number }>) {
    const response = await apiClient.put(`/matsistem/desempenos/${id}`, data);
    return response.data;
  },

  /**
   * Elimina un desempeño matemático
   */
  async deleteDesempeno(id: number) {
    const response = await apiClient.delete(`/matsistem/desempenos/${id}`);
    return response.data;
  },

  /**
   * Obtiene los niveles de logro para evaluación
   */
  async getNivelesLogro(): Promise<{ niveles: NivelLogroMatematica[] }> {
    const response = await apiClient.get<{ niveles: NivelLogroMatematica[] }>('/matsistem/niveles-logro');
    return response.data;
  },

  /**
   * Genera un examen de matemática con situación problemática
   */
  async generarExamen(request: {
    grado_id: number;
    competencia_id: number;
    desempeno_ids: number[];
    cantidad: number;
    situacion_base?: string;
    modelo?: string;
    nivel_dificultad?: 'basico' | 'intermedio' | 'avanzado';
    contenido_tematico?: string;
    tipo_producto?: number;
  }): Promise<any> {
    const response = await apiClient.post('/matsistem/generar', request);
    return response.data;
  },
};

export default desempenosService;

// =============================================================================
// SERVICIO DE UBIGEO (Provincias y Distritos)
// =============================================================================

export const ubigeoService = {
  async getProvincias(): Promise<Provincia[]> {
    const response = await apiClient.get<Provincia[]>('/ubigeo/provincias')
    return response.data
  },

  async getDistritos(provinciaId: number): Promise<Distrito[]> {
    const response = await apiClient.get<Distrito[]>(`/ubigeo/provincias/${provinciaId}/distritos`)
    return response.data
  },
}

// =============================================================================
// ADMIN USUARIOS SERVICE
// =============================================================================

export interface DocenteCreatePayload {
  dni?: string | null
  nombres?: string
  apellidos?: string
  profesion?: string
  rol_codigo: string
  ugel_id?: number | null
  institucion_educativa_id?: number | null
  provincia_id?: number | null
  distrito_id?: number | null
  is_active?: boolean
  password: string
  permisos_modulos?: string[] | null
}

export interface DocenteUpdatePayload {
  nombres?: string
  apellidos?: string
  profesion?: string
  rol_codigo?: string
  ugel_id?: number | null
  institucion_educativa_id?: number | null
  provincia_id?: number | null
  distrito_id?: number | null
  is_active?: boolean
  password?: string
  permisos_modulos?: string[] | null
}

export interface PaginatedResponse<T> {
  items: T[]
  total: number
  page: number
  size: number
  pages: number
}

// =============================================================================
// ROLES CONFIG SERVICE
// =============================================================================

export interface RolConfig {
  id: number
  codigo: string
  nombre: string
  descripcion: string | null
  nivel: number
  orden: number
  modulos_default: string[] | null
  modulos_efectivos: string[]
}

export const rolesConfigService = {
  async getAll(): Promise<RolConfig[]> {
    const response = await apiClient.get<RolConfig[]>('/admin/roles-config')
    return response.data
  },
  async update(rolCodigo: string, modulosDefault: string[] | null): Promise<RolConfig> {
    const response = await apiClient.put<RolConfig>(`/admin/roles-config/${rolCodigo}`, {
      modulos_default: modulosDefault,
    })
    return response.data
  },
}

export interface PersonaReniecData {
  dni: string
  nombres: string
  apellido_paterno: string
  apellido_materno: string
  nombre_completo: string
}

export interface ConsultaDniResponse {
  success: boolean
  message: string
  data: PersonaReniecData | null
}

export const reniecService = {
  async consultarDni(dni: string): Promise<ConsultaDniResponse> {
    const response = await apiClient.get<ConsultaDniResponse>(`/admin/consultar-dni/${dni}`)
    return response.data
  },
}

export const adminUsuariosService = {
  async getAll(page: number = 1, size: number = 10, search?: string): Promise<PaginatedResponse<Docente>> {
    const params: Record<string, any> = { page, size }
    if (search) {
      params.q = search;
    }
    const response = await apiClient.get<PaginatedResponse<Docente>>('/admin/docentes', { params })
    return response.data
  },

  async create(data: DocenteCreatePayload): Promise<Docente> {
    const response = await apiClient.post<Docente>('/admin/docentes', data)
    return response.data
  },

  async update(id: number, data: DocenteUpdatePayload): Promise<Docente> {
    const response = await apiClient.put<Docente>(`/admin/docentes/${id}`, data)
    return response.data
  },

  async delete(id: number): Promise<void> {
    await apiClient.delete(`/admin/docentes/${id}`)
  },

  async toggleActive(id: number): Promise<Docente> {
    const response = await apiClient.patch<Docente>(`/admin/docentes/${id}/toggle-active`)
    return response.data
  },
}

// =============================================================================
// SERVICIO DE EXÁMENES GUARDADOS
// =============================================================================

export const examenesService = {
  // --- Lectura ---
  async saveExamenLectura(data: any): Promise<any> {
    const response = await apiClient.post('/examenes/lectura', data);
    return response.data;
  },
  async getExamenesLectura(): Promise<any[]> {
    const response = await apiClient.get('/examenes/lectura');
    return response.data;
  },
  async getExamenLectura(id: number): Promise<any> {
    const response = await apiClient.get(`/examenes/lectura/${id}`);
    return response.data;
  },
  async deleteExamenLectura(id: number): Promise<void> {
    await apiClient.delete(`/examenes/lectura/${id}`);
  },

  // --- Matemática ---
  async saveExamenMatematica(data: any): Promise<any> {
    const response = await apiClient.post('/examenes/matematica', data);
    return response.data;
  },
  async getExamenesMatematica(): Promise<any[]> {
    const response = await apiClient.get('/examenes/matematica');
    return response.data;
  },
  async getExamenMatematica(id: number): Promise<any> {
    const response = await apiClient.get(`/examenes/matematica/${id}`);
    return response.data;
  },
  async deleteExamenMatematica(id: number): Promise<void> {
    await apiClient.delete(`/examenes/matematica/${id}`);
  },
};

// =============================================================================
// SERVICIO DE ORGANIZACIÓN (UGELes e IEs)
// =============================================================================

import type { Ugel, InstitucionEducativa, Grado as GradoType } from '../types'

export interface UgelCreatePayload {
  codigo: string
  nombre: string
  provincia_id?: number | null
  is_active?: boolean
}

export interface IECreatePayload {
  codigo_modular: string
  nombre: string
  nivel_educativo: string[]
  direccion?: string | null
  ugel_id: number
  distrito_id?: number | null
  is_active?: boolean
}

export const organizacionService = {
  async getUgeles(soloActivas = false): Promise<Ugel[]> {
    const response = await apiClient.get<Ugel[]>('/organizacion/ugeles', {
      params: { solo_activas: soloActivas },
    })
    return response.data
  },
  async createUgel(data: UgelCreatePayload): Promise<Ugel> {
    const response = await apiClient.post<Ugel>('/organizacion/ugeles', data)
    return response.data
  },
  async updateUgel(id: number, data: Partial<UgelCreatePayload>): Promise<Ugel> {
    const response = await apiClient.put<Ugel>(`/organizacion/ugeles/${id}`, data)
    return response.data
  },
  async deleteUgel(id: number): Promise<void> {
    await apiClient.delete(`/organizacion/ugeles/${id}`)
  },

  async getInstituciones(ugelId?: number, soloActivas = false): Promise<InstitucionEducativa[]> {
    const response = await apiClient.get<InstitucionEducativa[]>('/organizacion/instituciones', {
      params: { ugel_id: ugelId, solo_activas: soloActivas },
    })
    return response.data
  },
  async getInstitucionesPaginado(params: {
    page?: number
    size?: number
    ugelId?: number
    provinciaId?: number
    search?: string
    soloActivas?: boolean
  }): Promise<PaginatedResponse<InstitucionEducativa>> {
    const response = await apiClient.get<PaginatedResponse<InstitucionEducativa>>('/organizacion/instituciones/paginado', {
      params: {
        page: params.page,
        size: params.size,
        ugel_id: params.ugelId,
        provincia_id: params.provinciaId,
        search: params.search,
        solo_activas: params.soloActivas,
      },
    })
    return response.data
  },
  async getInstitucion(id: number): Promise<InstitucionEducativa> {
    const response = await apiClient.get<InstitucionEducativa>(`/organizacion/instituciones/${id}`)
    return response.data
  },
  async createInstitucion(data: IECreatePayload): Promise<InstitucionEducativa> {
    const response = await apiClient.post<InstitucionEducativa>('/organizacion/instituciones', data)
    return response.data
  },
  async updateInstitucion(id: number, data: Partial<IECreatePayload>): Promise<InstitucionEducativa> {
    const response = await apiClient.put<InstitucionEducativa>(`/organizacion/instituciones/${id}`, data)
    return response.data
  },
  async deleteInstitucion(id: number): Promise<void> {
    await apiClient.delete(`/organizacion/instituciones/${id}`)
  },

  async getMiUgel(): Promise<Ugel> {
    const response = await apiClient.get<Ugel>('/organizacion/mi-ugel')
    return response.data
  },
  async getMiInstitucion(): Promise<InstitucionEducativa> {
    const response = await apiClient.get<InstitucionEducativa>('/organizacion/mi-institucion')
    return response.data
  },
  async getGrados(): Promise<GradoType[]> {
    const response = await apiClient.get<GradoType[]>('/organizacion/grados')
    return response.data
  },
  async getIEAnalytics(ieId: number): Promise<{
    total_estudiantes: number
    total_docentes: number
    total_examenes_lectura: number
    total_examenes_matematica: number
    total_examenes: number
    total_asignaciones: number
    total_completados: number
    recientes: Array<{ id: number; titulo: string; grado: string; area: string; fecha: string | null; docente: string }>
  }> {
    const response = await apiClient.get(`/organizacion/instituciones/${ieId}/analytics`)
    return response.data
  },
}

// =============================================================================
// SERVICIO DE REGISTRO Y CÓDIGOS DE CLASE
// =============================================================================

export interface CodigoClase {
  id: number
  codigo: string
  grado_id: number
  grado_nombre: string | null
  seccion: string
  año_escolar: number
  max_estudiantes: number
  is_active: boolean
  fecha_creacion: string | null
  fecha_expiracion: string | null
  institucion_nombre: string | null
  total_estudiantes: number
  creado_por_id: number | null
  creado_por_nombre: string | null
}

export interface CodigoClaseCreatePayload {
  grado_id: number
  seccion: string
  año_escolar?: number
  max_estudiantes?: number
  fecha_expiracion?: string | null
}

export interface RegistroEstudiantePayload {
  codigo_clase: string
  nombres: string
  apellidos: string
  dni?: string | null
  password: string
}

export const codigosClaseService = {
  async getAll(): Promise<CodigoClase[]> {
    const response = await apiClient.get<CodigoClase[]>('/codigos-clase')
    return response.data
  },
  async create(data: CodigoClaseCreatePayload): Promise<CodigoClase> {
    const response = await apiClient.post<CodigoClase>('/codigos-clase', data)
    return response.data
  },
  async toggle(id: number): Promise<{ id: number; is_active: boolean }> {
    const response = await apiClient.put(`/codigos-clase/${id}/toggle`)
    return response.data
  },
  async delete(id: number): Promise<void> {
    await apiClient.delete(`/codigos-clase/${id}`)
  },
}

export const registroService = {
  async registrarEstudiante(data: RegistroEstudiantePayload) {
    const response = await apiClient.post('/registro/estudiante', data)
    return response.data
  },
  async validarCodigo(codigo: string) {
    const response = await apiClient.get(`/registro/validar-codigo/${codigo}`)
    return response.data
  },
}


// =============================================================================
// SERVICIO DE ASIGNACIONES DE EXÁMENES
// =============================================================================

export interface AsignacionPayload {
  tipo_examen: 'lectura' | 'matematica'
  examen_id: number
  codigo_clase_id?: number | null
  grado_id?: number | null
  seccion?: string | null
  año_escolar?: number | null
  fecha_inicio?: string | null
  fecha_fin?: string | null
  duracion_minutos?: number | null
  intentos_permitidos?: number
  mezclar_preguntas?: boolean
  mezclar_alternativas?: boolean
}

export interface Asignacion {
  id: number
  tipo_examen: string
  grado_id: number
  seccion: string | null
  año_escolar: number | null
  fecha_inicio: string | null
  fecha_fin: string | null
  duracion_minutos: number | null
  intentos_permitidos: number
  mezclar_preguntas?: boolean
  mezclar_alternativas?: boolean
  is_active: boolean
  fecha_creacion: string
}

export interface UpdateAsignacionPayload {
  fecha_inicio: string | null
  fecha_fin: string | null
  duracion_minutos?: number | null
  intentos_permitidos: number
  mezclar_preguntas: boolean
  mezclar_alternativas: boolean
  is_active: boolean
}

export interface ClasificacionNiveles {
  total_clasificados: number
  pre_inicio: number
  inicio: number
  proceso: number
  satisfactorio: number
  sin_nivel: number
}

// Opciones jerárquicas para el filtro de la clasificación (UGEL → IE → docente → aula)
export interface FiltroUgel {
  id: number
  nombre: string | null
}

export interface FiltroInstitucion {
  id: number
  nombre: string | null
  ugel_id: number | null
}

export interface FiltroDocente {
  id: number
  nombre: string | null
  institucion_educativa_ids: number[]
  ugel_ids: number[]
}

export interface FiltroAula {
  key: string
  grado_id: number
  grado_nombre: string | null
  seccion: string | null
  año_escolar: number | null
  institucion_educativa_id: number
  institucion_nombre: string | null
  ugel_id: number | null
  ugel_nombre: string | null
  docente_ids: number[]
  docente_nombres: string[]
}

export interface FiltrosClasificacion {
  ugeles: FiltroUgel[]
  instituciones: FiltroInstitucion[]
  docentes: FiltroDocente[]
  aulas: FiltroAula[]
}

export interface ClasificacionFiltro {
  ugel_id?: number
  institucion_educativa_id?: number
  docente_id?: number
  grado_id?: number
  seccion?: string | null
  año_escolar?: number
}

export interface ReporteEstudianteFila {
  asignacion_id: number
  ugel: string | null
  institucion_educativa: string | null
  codigo_modular: string | null
  docente: string | null
  area: string
  examen: string | null
  grado: string | null
  seccion: string | null
  año_escolar: number | null
  codigo_estudiante: string | null
  dni: string | null
  estudiante: string
  estado: string
  numero_intento: number
  nota_vigesimal: number | null
  nivel_logro: string | null
  nivel_logro_label: string | null
  nivel_cneb: string | null
  puntaje_total: number | null
  correctas: number | null
  total_preguntas: number | null
  fecha_inicio: string | null
  fecha_fin: string | null
  fecha_asignacion: string | null
}

export interface ReporteEstudiantesFiltro extends ClasificacionFiltro {
  asignacion_id?: number
}

export const asignacionesService = {
  async asignar(data: AsignacionPayload): Promise<Asignacion> {
    const response = await apiClient.post<Asignacion>('/examenes/asignar', data)
    return response.data
  },
  async getAsignaciones(): Promise<Asignacion[]> {
    const response = await apiClient.get<Asignacion[]>('/examenes/asignaciones')
    return response.data
  },
  async getResultados(id: number) {
    const response = await apiClient.get(`/examenes/asignaciones/${id}/resultados`)
    return response.data
  },
  async getFiltros(): Promise<FiltrosClasificacion> {
    const response = await apiClient.get<FiltrosClasificacion>('/examenes/asignaciones/filtros')
    return response.data
  },
  async getClasificacion(filtro?: ClasificacionFiltro): Promise<ClasificacionNiveles> {
    const response = await apiClient.get<ClasificacionNiveles>('/examenes/asignaciones/clasificacion', {
      params: filtro,
    })
    return response.data
  },
  async getReporteEstudiantes(filtro?: ReporteEstudiantesFiltro): Promise<ReporteEstudianteFila[]> {
    const response = await apiClient.get<ReporteEstudianteFila[]>(
      '/examenes/asignaciones/reporte-estudiantes',
      { params: filtro },
    )
    return response.data
  },
  async updateAsignacion(id: number, data: UpdateAsignacionPayload): Promise<void> {
    await apiClient.put(`/examenes/asignaciones/${id}`, data)
  },
  async toggleActive(id: number): Promise<{ id: number; is_active: boolean }> {
    const response = await apiClient.patch<{ id: number; is_active: boolean }>(`/examenes/asignaciones/${id}/toggle-active`)
    return response.data
  },
}

// =============================================================================
// SERVICIO DE GESTIÓN DE ESTUDIANTES POR DOCENTE
// =============================================================================

export interface EstudianteDocente {
  id: number
  codigo_estudiante: string | null
  nombres: string | null
  apellidos: string | null
  dni: string | null
  // Datos de la matrícula activa
  matricula_id: number | null
  grado_id: number | null
  grado_nombre: string | null
  seccion: string | null
  año_escolar: number | null
  is_active: boolean
  fecha_creacion: string | null
}

export interface RegistrarEstudianteDirectoPayload {
  nombres: string
  apellidos: string
  dni?: string | null
  password: string
  grado_id: number
  seccion: string
  año_escolar?: number
}

export interface ImportarEstudianteFilaPayload {
  dni?: string | null
  nombres: string
  apellidos: string
}

export interface ImportarEstudiantesPayload {
  grado_id: number
  seccion: string
  password?: string
  año_escolar?: number
  estudiantes: ImportarEstudianteFilaPayload[]
}

export interface RegistroEstudianteDirectoResponse {
  id: number
  codigo_estudiante: string
  nombres: string | null
  apellidos: string | null
  grado: string | null
  seccion: string | null
  institucion: string | null
}

export interface ImportarEstudiantesResponse {
  creados: number
  omitidos: number
  omitidos_dnis: string[]
  omitidos_nombres?: string[]
  password: string
}

export const docenteEstudiantesService = {
  async getMisEstudiantes(params?: { grado_id?: number; seccion?: string; año_escolar?: number; q?: string; page?: number; size?: number }): Promise<PaginatedResponse<EstudianteDocente>> {
    const response = await apiClient.get<PaginatedResponse<EstudianteDocente>>('/docente/mis-estudiantes', { params })
    return response.data
  },

  async registrar(data: RegistrarEstudianteDirectoPayload): Promise<RegistroEstudianteDirectoResponse> {
    const response = await apiClient.post<RegistroEstudianteDirectoResponse>('/docente/registrar-estudiante', data)
    return response.data
  },

  async importarNomina(data: ImportarEstudiantesPayload): Promise<ImportarEstudiantesResponse> {
    const response = await apiClient.post<ImportarEstudiantesResponse>('/docente/importar-estudiantes', data)
    return response.data
  },

  async activarPendientes(password: string): Promise<{ activados: number; password: string }> {
    const response = await apiClient.post<{ activados: number; password: string }>(
      '/docente/mis-estudiantes/activar-pendientes',
      { password },
    )
    return response.data
  },

  async actualizar(id: number, data: RegistrarEstudianteDirectoPayload): Promise<EstudianteDocente> {
    const response = await apiClient.put<EstudianteDocente>(`/docente/mis-estudiantes/${id}`, data)
    return response.data
  },

  async toggle(id: number): Promise<{ id: number; is_active: boolean }> {
    const response = await apiClient.patch<{ id: number; is_active: boolean }>(`/docente/mis-estudiantes/${id}/toggle-active`)
    return response.data
  },

  async nuevaMatricula(id: number, data: { grado_id: number; seccion: string; año_escolar: number }): Promise<EstudianteDocente> {
    const response = await apiClient.post<EstudianteDocente>(`/docente/mis-estudiantes/${id}/nueva-matricula`, data)
    return response.data
  },
}

// =============================================================================
// SERVICIO DE GESTIÓN DE ESTUDIANTES (Admin DRE / UGEL / Director)
// =============================================================================

export interface EstudianteGestionItem {
  id: number
  dni: string | null
  codigo_estudiante: string | null
  nombres: string | null
  apellidos: string | null
  is_active: boolean
  creado_por_id: number | null
  creado_por_nombre: string | null
  institucion_educativa_id: number | null
  institucion_nombre: string | null
  ugel_id: number | null
  grado_id: number | null
  grado_nombre: string | null
  seccion: string | null
  año_escolar: number | null
  intentos: number
}

export interface GestionEstudiantesFiltros {
  page?: number
  size?: number
  q?: string
  institucion_educativa_id?: number
  grado_id?: number
  seccion?: string
  creado_por_id?: number
  año_escolar?: number
}

export interface TransferirEstudiantesPayload {
  estudiante_ids: number[]
  nuevo_creador_id?: number
  nueva_institucion_educativa_id?: number
  nuevo_grado_id?: number
  nueva_seccion?: string
  año_escolar?: number
}

export const gestionEstudiantesService = {
  async listar(params: GestionEstudiantesFiltros): Promise<PaginatedResponse<EstudianteGestionItem>> {
    const response = await apiClient.get<PaginatedResponse<EstudianteGestionItem>>('/gestion-estudiantes', { params })
    return response.data
  },

  async transferir(data: TransferirEstudiantesPayload): Promise<{ actualizados: number }> {
    const response = await apiClient.post<{ actualizados: number }>('/gestion-estudiantes/transferir', data)
    return response.data
  },

  async eliminar(estudiante_ids: number[], forzar = false): Promise<{ eliminados: number; intentos_eliminados: number }> {
    const response = await apiClient.post<{ eliminados: number; intentos_eliminados: number }>(
      '/gestion-estudiantes/eliminar',
      { estudiante_ids, forzar },
    )
    return response.data
  },
}

export const monitoreoService = {
  async getResumen(): Promise<ResumenMonitoreo> {
    const response = await apiClient.get<ResumenMonitoreo>('/monitoreo/resumen')
    return response.data
  },

  async getSesionesActivas(params?: { q?: string; rol?: string }): Promise<SesionAcceso[]> {
    const response = await apiClient.get<SesionAcceso[]>('/monitoreo/sesiones-activas', { params })
    return response.data
  },

  async getSesiones(filtros: SesionesFiltros = {}): Promise<PaginatedResponse<SesionAcceso>> {
    const response = await apiClient.get<PaginatedResponse<SesionAcceso>>('/monitoreo/sesiones', {
      params: filtros,
    })
    return response.data
  },

  async getReporte(filtros: SesionesFiltros = {}): Promise<ReporteSesiones> {
    const response = await apiClient.get<ReporteSesiones>('/monitoreo/reporte', {
      params: filtros,
    })
    return response.data
  },

  async getEstadisticas(): Promise<EstadisticasMonitoreo> {
    const response = await apiClient.get<EstadisticasMonitoreo>('/monitoreo/estadisticas')
    return response.data
  },

  async cerrarSesion(id: number): Promise<void> {
    await apiClient.post(`/monitoreo/sesiones/${id}/cerrar`)
  },
}

// ─── Reportes e incidentes ──────────────────────────────────────────────────
export const reportesService = {
  async crear(payload: ReporteCreatePayload): Promise<Reporte> {
    const response = await apiClient.post<Reporte>('/reportes', payload)
    return response.data
  },

  async misReportes(params: { page?: number; size?: number } = {}): Promise<PaginatedResponse<Reporte>> {
    const response = await apiClient.get<PaginatedResponse<Reporte>>('/reportes/mios', { params })
    return response.data
  },

  async resumen(): Promise<ReporteResumen> {
    const response = await apiClient.get<ReporteResumen>('/reportes/resumen')
    return response.data
  },

  async listar(filtros: ReporteFiltros = {}): Promise<PaginatedResponse<Reporte>> {
    const response = await apiClient.get<PaginatedResponse<Reporte>>('/reportes', { params: filtros })
    return response.data
  },

  async atender(id: number, payload: ReporteUpdatePayload): Promise<Reporte> {
    const response = await apiClient.patch<Reporte>(`/reportes/${id}`, payload)
    return response.data
  },

  async subirAdjuntos(id: number, files: File[]): Promise<ReporteAdjunto[]> {
    const formData = new FormData()
    files.forEach((file) => formData.append('files', file))
    const response = await apiClient.post<ReporteAdjunto[]>(`/reportes/${id}/adjuntos`, formData, {
      headers: { 'Content-Type': 'multipart/form-data' },
      timeout: 120000,
    })
    return response.data
  },

  async descargarAdjunto(id: number): Promise<Blob> {
    const response = await apiClient.get(`/reportes/adjuntos/${id}`, { responseType: 'blob' })
    return response.data as Blob
  },
}

// ─── Tiempo real (WebSocket) ────────────────────────────────────────────────
export interface TicketTiempoReal {
  ticket: string
  canales: string[]
  expires_in: number
  poll_ms: number
}

export const realtimeService = {
  /**
   * Ticket de conexión del socket. Se firma con los canales ya autorizados
   * por el servidor para los recursos pedidos.
   */
  async getTicket(asignacionIds: number[] = []): Promise<TicketTiempoReal> {
    const response = await apiClient.post<TicketTiempoReal>('/realtime/ticket', {
      asignacion_ids: asignacionIds,
    })
    return response.data
  },
}
