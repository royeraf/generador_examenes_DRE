<script setup lang="ts">
import { computed, nextTick, onMounted, onUnmounted, ref, type Component } from 'vue';
import { useRoute } from 'vue-router';
import {
  AlertTriangle,
  Bug,
  CheckCircle2,
  ChevronLeft,
  ChevronRight,
  Clock,
  Download,
  FileText,
  FileWarning,
  Image as ImageIcon,
  KeyRound,
  Lightbulb,
  Loader2,
  MessageSquare,
  MessageSquareWarning,
  Paperclip,
  Send,
  Trash2,
  UploadCloud,
  X,
} from 'lucide-vue-next';
import { reportesService } from '../../../shared/services/api';
import type {
  EstadoReporte,
  Reporte,
  ReporteAdjunto,
  SeveridadReporte,
  TipoReporte,
} from '../../../shared/types/reporte';
import { useAuthStore } from '../../../stores/auth';
import { Toast } from '../../../shared/utils/swal';
import { formatFileSize } from '../../../shared/utils/uploadFeedback';
import { useField, useForm } from 'vee-validate';
import * as yup from 'yup';

type Tab = 'nuevo' | 'historial';

interface TipoOpcion {
  value: TipoReporte;
  label: string;
  icon: Component;
}

const route = useRoute();
const auth = useAuthStore();

const props = withDefaults(defineProps<{ bottomClass?: string }>(), {
  bottomClass: 'bottom-12 sm:bottom-14',
});

const abierto = ref(false);
const tab = ref<Tab>('nuevo');
const enviando = ref(false);
const error = ref('');
const exito = ref<Reporte | null>(null);
const advertencia = ref('');

// ── Adjuntos ────────────────────────────────────────────────────────────────
interface AdjuntoSeleccionado {
  id: string;
  file: File;
}

const MAX_ADJUNTOS = 3;
const MAX_ADJUNTO_MB = 5;
const MAX_TOTAL_ADJUNTOS_MB = 13;
const EXT_ADJUNTO_PERMITIDAS = ['png', 'jpg', 'jpeg', 'webp', 'pdf'];
const adjuntos = ref<AdjuntoSeleccionado[]>([]);
const errorAdjuntos = ref('');
const arrastrando = ref(false);
const fileInput = ref<HTMLInputElement | null>(null);
const descargandoId = ref<number | null>(null);

const historial = ref<Reporte[]>([]);
const cargandoHistorial = ref(false);
const errorHistorial = ref('');
const page = ref(1);
const pages = ref(1);
const totalHistorial = ref(0);

const tipoOpciones: TipoOpcion[] = [
  { value: 'falla_tecnica', label: 'Falla técnica', icon: Bug },
  { value: 'problema_examen', label: 'Examen', icon: FileWarning },
  { value: 'acceso_cuenta', label: 'Mi cuenta', icon: KeyRound },
  { value: 'sugerencia', label: 'Sugerencia', icon: Lightbulb },
  { value: 'otro', label: 'Otro', icon: MessageSquare },
];

const tipoLabels: Record<TipoReporte, string> = {
  falla_tecnica: 'Falla técnica',
  problema_examen: 'Problema en examen',
  acceso_cuenta: 'Acceso o cuenta',
  sugerencia: 'Sugerencia',
  otro: 'Otro',
};

const tipoIconos: Record<TipoReporte, Component> = {
  falla_tecnica: Bug,
  problema_examen: FileWarning,
  acceso_cuenta: KeyRound,
  sugerencia: Lightbulb,
  otro: MessageSquare,
};

const severidades: { value: SeveridadReporte; label: string; activo: string }[] = [
  { value: 'baja', label: 'Baja', activo: 'border-emerald-400 bg-emerald-50 text-emerald-700 dark:bg-emerald-900/30 dark:text-emerald-300 dark:border-emerald-700' },
  { value: 'media', label: 'Media', activo: 'border-amber-400 bg-amber-50 text-amber-700 dark:bg-amber-900/30 dark:text-amber-300 dark:border-amber-700' },
  { value: 'alta', label: 'Alta', activo: 'border-rose-400 bg-rose-50 text-rose-700 dark:bg-rose-900/30 dark:text-rose-300 dark:border-rose-700' },
];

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
};

const contactoInicial = computed(() => auth.user?.email || auth.user?.telefono || '');

const resumenFormulario = computed(() => ({
  pantalla: route.fullPath,
  rol: auth.userRole ?? '—',
}));

// ── Validación con vee-validate + yup ────────────────────────────────────────
const TIPOS_VALIDOS: TipoReporte[] = [
  'falla_tecnica',
  'problema_examen',
  'acceso_cuenta',
  'sugerencia',
  'otro',
];
const SEVERIDADES_VALIDAS: SeveridadReporte[] = ['baja', 'media', 'alta'];

const reporteSchema = yup.object({
  tipo: yup
    .mixed<TipoReporte>()
    .oneOf(TIPOS_VALIDOS, 'Selecciona un tipo de problema')
    .required('Selecciona un tipo de problema'),
  severidad: yup
    .mixed<SeveridadReporte>()
    .oneOf(SEVERIDADES_VALIDAS, 'Selecciona el nivel de impacto')
    .required('Selecciona el nivel de impacto'),
  asunto: yup
    .string()
    .trim()
    .required('El asunto es obligatorio')
    .min(5, 'El asunto debe tener al menos 5 caracteres')
    .max(150, 'El asunto no debe superar los 150 caracteres'),
  descripcion: yup
    .string()
    .trim()
    .required('La descripción es obligatoria')
    .min(10, 'Cuéntanos un poco más: mínimo 10 caracteres')
    .max(2000, 'La descripción no debe superar los 2000 caracteres'),
  contacto: yup.string().trim().max(200, 'Máximo 200 caracteres').default(''),
});

function valoresIniciales() {
  return {
    tipo: 'falla_tecnica' as TipoReporte,
    severidad: 'media' as SeveridadReporte,
    asunto: '',
    descripcion: '',
    contacto: contactoInicial.value,
  };
}

const { handleSubmit, resetForm } = useForm({
  validationSchema: reporteSchema,
  initialValues: valoresIniciales(),
});

const { value: tipo, errorMessage: tipoError } = useField<TipoReporte>('tipo');
const { value: severidad, errorMessage: severidadError } = useField<SeveridadReporte>('severidad');
const { value: asunto, errorMessage: asuntoError } = useField<string>('asunto');
const { value: descripcion, errorMessage: descripcionError } = useField<string>('descripcion');
const { value: contacto, errorMessage: contactoError } = useField<string>('contacto');

function mensajeError(e: unknown): string {
  const detalle = (e as { response?: { data?: { detail?: unknown } } })?.response?.data?.detail;
  if (typeof detalle === 'string') return detalle;
  if (Array.isArray(detalle)) {
    return detalle
      .map((item) => (item as { msg?: string })?.msg)
      .filter(Boolean)
      .join('. ');
  }
  return 'No se pudo enviar el reporte. Revisa tu conexión e inténtalo otra vez.';
}

function claseCampo(conError: string | undefined): string {
  return conError
    ? 'border-rose-400 focus:border-rose-500 focus:ring-rose-500/40 dark:border-rose-500 dark:focus:border-rose-500'
    : 'border-slate-300 dark:border-slate-700 focus:border-amber-400 dark:focus:border-amber-500 focus:ring-amber-500/50';
}

function esImagen(mime: string): boolean {
  return mime.startsWith('image/');
}

function tamanoLegible(bytes: number): string {
  return formatFileSize(bytes / 1024);
}

function abrirSelectorArchivos() {
  fileInput.value?.click();
}

function onArchivosSeleccionados(event: Event) {
  const input = event.target as HTMLInputElement;
  agregarArchivos(Array.from(input.files ?? []));
  input.value = '';
}

function agregarArchivos(seleccionados: File[]) {
  errorAdjuntos.value = '';

  for (const file of seleccionados) {
    const extension = file.name.split('.').pop()?.toLowerCase() ?? '';
    if (!EXT_ADJUNTO_PERMITIDAS.includes(extension)) {
      errorAdjuntos.value = `«${file.name}» no es válido. Adjunta PNG, JPG, WEBP o PDF.`;
      continue;
    }
    if (file.size > MAX_ADJUNTO_MB * 1024 * 1024) {
      errorAdjuntos.value = `«${file.name}» supera los ${MAX_ADJUNTO_MB} MB.`;
      continue;
    }
    if (adjuntos.value.some((a) => a.file.name === file.name && a.file.size === file.size)) {
      continue;
    }
    if (adjuntos.value.length >= MAX_ADJUNTOS) {
      errorAdjuntos.value = `Puedes adjuntar máximo ${MAX_ADJUNTOS} archivos.`;
      break;
    }
    const totalActual = adjuntos.value.reduce((total, a) => total + a.file.size, 0);
    if (totalActual + file.size > MAX_TOTAL_ADJUNTOS_MB * 1024 * 1024) {
      errorAdjuntos.value = `Los adjuntos superan el máximo de ${MAX_TOTAL_ADJUNTOS_MB} MB en total.`;
      continue;
    }
    adjuntos.value.push({ id: `${file.name}-${file.size}-${file.lastModified}`, file });
  }
}

function onDropArchivos(event: DragEvent) {
  arrastrando.value = false;
  agregarArchivos(Array.from(event.dataTransfer?.files ?? []));
}

function quitarAdjunto(id: string) {
  adjuntos.value = adjuntos.value.filter((a) => a.id !== id);
  errorAdjuntos.value = '';
}

async function descargarAdjunto(adjunto: ReporteAdjunto) {
  descargandoId.value = adjunto.id;
  try {
    const blob = await reportesService.descargarAdjunto(adjunto.id);
    const url = URL.createObjectURL(blob);
    const enlace = document.createElement('a');
    enlace.href = url;
    enlace.download = adjunto.nombre_original;
    enlace.rel = 'noopener';
    document.body.appendChild(enlace);
    enlace.click();
    enlace.remove();
    window.setTimeout(() => URL.revokeObjectURL(url), 30000);
  } catch {
    Toast.fire({ icon: 'error', title: 'No se pudo descargar el adjunto' });
  } finally {
    descargandoId.value = null;
  }
}

function abrir() {
  abierto.value = true;
  tab.value = 'nuevo';
  exito.value = null;
  error.value = '';
  advertencia.value = '';
  adjuntos.value = [];
  errorAdjuntos.value = '';
  resetForm({ values: valoresIniciales() });
  document.body.style.overflow = 'hidden';
  nextTick(() => document.getElementById('reporte-asunto')?.focus());
}

function cerrar() {
  abierto.value = false;
  document.body.style.overflow = '';
}

function onEscape(event: KeyboardEvent) {
  if (event.key === 'Escape' && abierto.value) cerrar();
}

const enviar = handleSubmit(async (values) => {
  error.value = '';
  advertencia.value = '';
  enviando.value = true;
  try {
    let creado = await reportesService.crear({
      tipo: values.tipo as TipoReporte,
      severidad: values.severidad as SeveridadReporte,
      asunto: values.asunto,
      descripcion: values.descripcion,
      contacto: values.contacto?.trim() || null,
      ruta: route.fullPath,
      navegador: navigator.userAgent.slice(0, 400),
    });

    if (adjuntos.value.length) {
      try {
        const subidos = await reportesService.subirAdjuntos(
          creado.id,
          adjuntos.value.map((a) => a.file),
        );
        creado = { ...creado, adjuntos: subidos };
      } catch (e) {
        advertencia.value = `El reporte se registró, pero los adjuntos no se pudieron subir: ${mensajeError(e)}`;
      }
    }

    exito.value = creado;
    adjuntos.value = [];
    errorAdjuntos.value = '';
    resetForm({ values: valoresIniciales() });
    historial.value = [];
    totalHistorial.value = 0;
  } catch (e) {
    error.value = mensajeError(e);
  } finally {
    enviando.value = false;
  }
});

async function cargarHistorial(pagina = 1) {
  cargandoHistorial.value = true;
  errorHistorial.value = '';
  try {
    const data = await reportesService.misReportes({ page: pagina, size: 8 });
    historial.value = data.items;
    page.value = data.page;
    pages.value = data.pages;
    totalHistorial.value = data.total;
  } catch {
    errorHistorial.value = 'No se pudo cargar tu historial. Inténtalo otra vez.';
  } finally {
    cargandoHistorial.value = false;
  }
}

function verHistorial() {
  tab.value = 'historial';
  exito.value = null;
  error.value = '';
  if (!historial.value.length) cargarHistorial(1);
}

function nuevoReporte() {
  tab.value = 'nuevo';
  exito.value = null;
  error.value = '';
  advertencia.value = '';
  adjuntos.value = [];
  errorAdjuntos.value = '';
  resetForm({ values: valoresIniciales() });
}

function cambiarPagina(destino: number) {
  if (destino < 1 || destino > pages.value || destino === page.value) return;
  cargarHistorial(destino);
}

function formatFecha(iso: string | null): string {
  if (!iso) return '—';
  const fecha = new Date(iso);
  if (Number.isNaN(fecha.getTime())) return '—';
  return fecha.toLocaleString('es-PE', {
    timeZone: 'America/Lima',
    day: '2-digit',
    month: 'short',
    year: 'numeric',
    hour: '2-digit',
    minute: '2-digit',
  });
}

function ticket(id: number): string {
  return `REP-${String(id).padStart(5, '0')}`;
}

onMounted(() => window.addEventListener('keydown', onEscape));
onUnmounted(() => {
  window.removeEventListener('keydown', onEscape);
  document.body.style.overflow = '';
});
</script>

<template>
  <!-- Botón flotante: solo se monta en las pantallas de inicio -->
  <button
    type="button"
    class="group fixed right-4 sm:right-6 z-50 inline-flex items-center gap-2.5 rounded-full bg-gradient-to-r from-amber-500 to-orange-600 px-4 py-3 sm:px-5 text-white shadow-lg shadow-orange-500/30 hover:shadow-xl hover:shadow-orange-500/40 hover:-translate-y-0.5 active:translate-y-0 transition-all duration-200 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-amber-500 focus-visible:ring-offset-2 focus-visible:ring-offset-white dark:focus-visible:ring-offset-slate-950 cursor-pointer"
    :class="props.bottomClass"
    aria-label="Reportar un problema o incidente"
    title="Reportar un problema o incidente"
    @click="abrir"
  >
    <span class="relative flex items-center justify-center">
      <MessageSquareWarning class="w-5 h-5" />
      <span class="absolute -top-1 -right-1 w-2 h-2 rounded-full bg-white/90 dark:bg-slate-900"></span>
    </span>
    <span class="hidden sm:inline text-xs font-bold tracking-wide">Reportar un problema</span>
  </button>

  <Teleport to="body">
    <Transition
      enter-active-class="transition duration-300 ease-out"
      enter-from-class="opacity-0"
      enter-to-class="opacity-100"
      leave-active-class="transition duration-200 ease-in"
      leave-from-class="opacity-100"
      leave-to-class="opacity-0"
    >
      <div
        v-if="abierto"
        class="fixed inset-0 z-[110] bg-slate-900/60 dark:bg-slate-950/80 backdrop-blur-sm"
        @click="cerrar"
      ></div>
    </Transition>

    <Transition
      enter-active-class="transition duration-300 ease-out transform"
      enter-from-class="translate-y-full sm:translate-y-6 sm:opacity-0"
      enter-to-class="translate-y-0 sm:opacity-100"
      leave-active-class="transition duration-200 ease-in transform"
      leave-from-class="translate-y-0 sm:opacity-100"
      leave-to-class="translate-y-full sm:translate-y-6 sm:opacity-0"
    >
      <div
        v-if="abierto"
        class="fixed bottom-0 inset-x-0 sm:inset-0 z-[111] flex sm:items-center sm:justify-center sm:p-6"
        role="dialog"
        aria-modal="true"
        aria-labelledby="reporte-titulo"
      >
        <div
          class="w-full sm:max-w-xl bg-white dark:bg-slate-900 rounded-t-[2rem] sm:rounded-2xl border-t sm:border border-slate-200 dark:border-slate-800 shadow-2xl flex flex-col max-h-[92dvh] sm:max-h-[85vh] overflow-hidden"
        >
          <!-- Handle móvil -->
          <div class="py-3 flex justify-center shrink-0 cursor-pointer sm:hidden" @click="cerrar">
            <div class="w-12 h-1.5 bg-slate-300 dark:bg-slate-700 rounded-full"></div>
          </div>

          <!-- Cabecera -->
          <div class="px-4 sm:px-6 pb-3 sm:pb-4 sm:pt-6 border-b border-slate-100 dark:border-slate-800 flex items-start justify-between gap-3 sm:gap-4 shrink-0">
            <div class="flex items-start gap-2.5 sm:gap-3 min-w-0">
              <div class="w-9 h-9 sm:w-10 sm:h-10 rounded-xl bg-gradient-to-br from-amber-400 to-orange-500 flex items-center justify-center shadow-md shadow-orange-500/20 shrink-0">
                <MessageSquareWarning class="w-4 h-4 sm:w-5 sm:h-5 text-white" />
              </div>
              <div class="min-w-0">
                <h3 id="reporte-titulo" class="text-sm sm:text-base font-bold text-slate-900 dark:text-white leading-tight">
                  Reportar un problema
                </h3>
                <p class="text-[10px] sm:text-[11px] text-slate-400 dark:text-slate-500 mt-0.5 leading-snug">
                  Cuéntanos qué pasó y el equipo DRE lo revisará.
                </p>
              </div>
            </div>
            <button
              type="button"
              class="w-8 h-8 rounded-full flex items-center justify-center bg-slate-100 hover:bg-slate-200 dark:bg-slate-800 dark:hover:bg-slate-700 text-slate-500 dark:text-slate-400 transition-colors shrink-0 cursor-pointer"
              aria-label="Cerrar"
              @click="cerrar"
            >
              <X class="w-4 h-4" />
            </button>
          </div>

          <!-- Pestañas -->
          <div class="px-3 sm:px-6 pt-3 shrink-0">
            <div class="flex gap-1 p-1 rounded-xl bg-slate-100 dark:bg-slate-800/80">
              <button
                type="button"
                class="flex-1 inline-flex items-center justify-center gap-1 sm:gap-1.5 rounded-lg px-2 sm:px-3 py-2 text-[10px] sm:text-[11px] font-bold transition-colors cursor-pointer"
                :class="tab === 'nuevo'
                  ? 'bg-white dark:bg-slate-900 text-slate-800 dark:text-white shadow-sm'
                  : 'text-slate-500 dark:text-slate-400 hover:text-slate-700 dark:hover:text-slate-200'"
                @click="nuevoReporte"
              >
                <MessageSquareWarning class="w-3.5 h-3.5 shrink-0" />
                <span class="sm:hidden">Nuevo</span>
                <span class="hidden sm:inline">Nuevo reporte</span>
              </button>
              <button
                type="button"
                class="flex-1 inline-flex items-center justify-center gap-1 sm:gap-1.5 rounded-lg px-2 sm:px-3 py-2 text-[10px] sm:text-[11px] font-bold transition-colors cursor-pointer"
                :class="tab === 'historial'
                  ? 'bg-white dark:bg-slate-900 text-slate-800 dark:text-white shadow-sm'
                  : 'text-slate-500 dark:text-slate-400 hover:text-slate-700 dark:hover:text-slate-200'"
                @click="verHistorial"
              >
                <Clock class="w-3.5 h-3.5 shrink-0" />
                <span class="sm:hidden">Historial</span>
                <span class="hidden sm:inline">Mis reportes</span>
                <span
                  v-if="totalHistorial > 0"
                  class="text-[9px] sm:text-[10px] font-black tabular-nums rounded-full bg-slate-200 dark:bg-slate-700 px-1.5 py-0.5"
                >{{ totalHistorial }}</span>
              </button>
            </div>
          </div>

          <!-- Éxito -->
          <div v-if="exito" class="flex-1 flex flex-col min-h-0">
            <div class="flex-1 overflow-y-auto overscroll-contain px-4 sm:px-6 py-6 sm:py-8 flex flex-col items-center text-center">
              <div class="w-14 h-14 sm:w-16 sm:h-16 rounded-2xl bg-gradient-to-br from-emerald-400 to-teal-500 flex items-center justify-center shadow-lg shadow-emerald-500/25 mb-4">
                <CheckCircle2 class="w-7 h-7 sm:w-8 sm:h-8 text-white" />
              </div>
              <p class="text-[11px] font-black uppercase tracking-widest text-emerald-600 dark:text-emerald-400 mb-1">
                Reporte enviado
              </p>
              <h4 class="text-lg font-bold text-slate-900 dark:text-white">Gracias por avisarnos</h4>
              <p class="text-xs text-slate-500 dark:text-slate-400 leading-relaxed mt-2 max-w-sm">
                Registramos tu caso como
                <span class="font-bold text-slate-700 dark:text-slate-200">{{ ticket(exito.id) }}</span>.
                El equipo DRE lo revisará y dejará la respuesta en «Mis reportes».
              </p>
              <div class="mt-6 w-full rounded-xl border border-slate-200 dark:border-slate-800 bg-slate-50 dark:bg-slate-950/60 p-3 text-left">
                <p class="text-[11px] font-bold text-slate-700 dark:text-slate-200 line-clamp-2">{{ exito.asunto }}</p>
                <p class="text-[10px] text-slate-400 dark:text-slate-500 mt-1">{{ formatFecha(exito.fecha_creacion) }}</p>
                <p v-if="exito.adjuntos?.length" class="mt-1.5 inline-flex items-center gap-1 text-[10px] font-semibold text-slate-500 dark:text-slate-400">
                  <Paperclip class="w-3 h-3" />
                  {{ exito.adjuntos.length }} {{ exito.adjuntos.length === 1 ? 'archivo adjunto' : 'archivos adjuntos' }}
                </p>
              </div>

              <p v-if="advertencia" class="mt-3 w-full flex items-start gap-2 rounded-xl border border-amber-200 dark:border-amber-800/60 bg-amber-50 dark:bg-amber-900/20 px-3 py-2.5 text-[11px] font-semibold text-amber-700 dark:text-amber-300 text-left">
                <AlertTriangle class="w-4 h-4 shrink-0" />
                {{ advertencia }}
              </p>
            </div>
            <div
              class="shrink-0 border-t border-slate-100 dark:border-slate-800 p-4 flex flex-col sm:flex-row gap-2"
              style="padding-bottom: calc(1rem + env(safe-area-inset-bottom))"
            >
              <button
                type="button"
                class="w-full sm:flex-1 inline-flex items-center justify-center gap-2 rounded-xl border-2 border-slate-200 dark:border-slate-700 bg-white dark:bg-slate-800 px-4 py-2.5 text-xs font-bold text-slate-600 dark:text-slate-300 hover:bg-slate-50 dark:hover:bg-slate-700 transition-colors cursor-pointer"
                @click="verHistorial"
              >
                <Clock class="w-4 h-4" />
                Ver mis reportes
              </button>
              <button
                type="button"
                class="w-full sm:flex-1 inline-flex items-center justify-center gap-2 rounded-xl bg-gradient-to-r from-amber-500 to-orange-600 px-4 py-2.5 text-xs font-bold text-white shadow-md shadow-orange-500/20 hover:opacity-95 transition-opacity cursor-pointer"
                @click="cerrar"
              >
                Cerrar
              </button>
            </div>
          </div>

          <!-- Formulario -->
          <form
            v-else-if="tab === 'nuevo'"
            class="flex-1 flex flex-col min-h-0"
            novalidate
            @submit.prevent="enviar"
          >
            <div class="flex-1 overflow-y-auto overscroll-contain px-4 sm:px-6 py-4 space-y-4 sm:space-y-5">
              <div>
                <label class="block text-xs font-bold text-slate-600 dark:text-slate-300 mb-2">
                  ¿Qué tipo de problema tuviste?
                </label>
                <div class="grid grid-cols-2 sm:grid-cols-3 gap-1.5 sm:gap-2">
                  <button
                    v-for="opcion in tipoOpciones"
                    :key="opcion.value"
                    type="button"
                    class="inline-flex items-center gap-1.5 sm:gap-2 rounded-xl border px-2.5 sm:px-3 py-2.5 text-[10px] sm:text-[11px] font-bold text-left transition-colors cursor-pointer"
                    :class="tipoError
                      ? 'border-rose-400 bg-rose-50/60 text-slate-600 dark:border-rose-500 dark:bg-rose-900/10 dark:text-slate-300'
                      : tipo === opcion.value
                        ? 'border-amber-400 bg-amber-50 text-amber-700 dark:bg-amber-900/30 dark:text-amber-300 dark:border-amber-700'
                        : 'border-slate-200 dark:border-slate-700 bg-white dark:bg-slate-950/50 text-slate-500 dark:text-slate-400 hover:border-slate-300 dark:hover:border-slate-600'"
                    @click="tipo = opcion.value"
                  >
                    <component :is="opcion.icon" class="w-4 h-4 shrink-0" />
                    {{ opcion.label }}
                  </button>
                </div>
                <p v-if="tipoError" class="mt-1.5 text-[10px] font-semibold text-rose-600 dark:text-rose-400">
                  {{ tipoError }}
                </p>
              </div>

              <div>
                <label class="block text-xs font-bold text-slate-600 dark:text-slate-300 mb-2">
                  ¿Cuánto te afectó?
                </label>
                <div class="grid grid-cols-3 gap-1.5 sm:gap-2">
                  <button
                    v-for="opcion in severidades"
                    :key="opcion.value"
                    type="button"
                    class="rounded-xl border px-2 sm:px-3 py-2 text-[10px] sm:text-[11px] font-bold transition-colors cursor-pointer"
                    :class="severidadError
                      ? 'border-rose-400 bg-rose-50/60 text-slate-600 dark:border-rose-500 dark:bg-rose-900/10 dark:text-slate-300'
                      : severidad === opcion.value
                        ? opcion.activo
                        : 'border-slate-200 dark:border-slate-700 bg-white dark:bg-slate-950/50 text-slate-500 dark:text-slate-400 hover:border-slate-300 dark:hover:border-slate-600'"
                    @click="severidad = opcion.value"
                  >
                    {{ opcion.label }}
                  </button>
                </div>
                <p v-if="severidadError" class="mt-1.5 text-[10px] font-semibold text-rose-600 dark:text-rose-400">
                  {{ severidadError }}
                </p>
              </div>

              <div>
                <label for="reporte-asunto" class="block text-xs font-bold text-slate-600 dark:text-slate-300 mb-1.5">
                  Asunto
                </label>
                <input
                  id="reporte-asunto"
                  v-model="asunto"
                  type="text"
                  maxlength="150"
                  :aria-invalid="Boolean(asuntoError)"
                  placeholder="Ej. No pude enviar el examen de mi aula"
                  class="w-full rounded-xl border bg-white dark:bg-slate-950 px-3.5 py-2.5 text-sm text-slate-800 dark:text-slate-100 placeholder:text-slate-400 dark:placeholder:text-slate-500 focus:outline-none focus:ring-2 transition-colors"
                  :class="claseCampo(asuntoError)"
                />
                <p v-if="asuntoError" class="mt-1.5 text-[10px] font-semibold text-rose-600 dark:text-rose-400">
                  {{ asuntoError }}
                </p>
              </div>

              <div>
                <div class="flex items-center justify-between gap-2 mb-1.5">
                  <label for="reporte-descripcion" class="block text-xs font-bold text-slate-600 dark:text-slate-300">
                    ¿Qué pasó?
                  </label>
                  <span class="text-[10px] tabular-nums text-slate-400 dark:text-slate-500">
                    {{ descripcion.length }}/2000
                  </span>
                </div>
                <textarea
                  id="reporte-descripcion"
                  v-model="descripcion"
                  rows="4"
                  maxlength="2000"
                  :aria-invalid="Boolean(descripcionError)"
                  placeholder="Describe el problema, qué estabas haciendo y qué mensaje viste. Mientras más detalle, mejor podremos ayudarte."
                  class="w-full resize-none rounded-xl border bg-white dark:bg-slate-950 px-3.5 py-3 text-sm text-slate-800 dark:text-slate-100 placeholder:text-slate-400 dark:placeholder:text-slate-500 focus:outline-none focus:ring-2 transition-colors"
                  :class="claseCampo(descripcionError)"
                ></textarea>
                <p v-if="descripcionError" class="mt-1.5 text-[10px] font-semibold text-rose-600 dark:text-rose-400">
                  {{ descripcionError }}
                </p>
              </div>

              <div>
                <label for="reporte-contacto" class="block text-xs font-bold text-slate-600 dark:text-slate-300 mb-1.5">
                  Contacto <span class="font-normal text-slate-400 dark:text-slate-500">(opcional)</span>
                </label>
                <input
                  id="reporte-contacto"
                  v-model="contacto"
                  type="text"
                  maxlength="200"
                  :aria-invalid="Boolean(contactoError)"
                  placeholder="Correo o teléfono para responderte"
                  class="w-full rounded-xl border bg-white dark:bg-slate-950 px-3.5 py-2.5 text-sm text-slate-800 dark:text-slate-100 placeholder:text-slate-400 dark:placeholder:text-slate-500 focus:outline-none focus:ring-2 transition-colors"
                  :class="claseCampo(contactoError)"
                />
                <p v-if="contactoError" class="mt-1.5 text-[10px] font-semibold text-rose-600 dark:text-rose-400">
                  {{ contactoError }}
                </p>
              </div>

              <!-- Adjuntos -->
              <div>
                <div class="flex items-center justify-between gap-2 mb-1.5">
                  <label class="block text-xs font-bold text-slate-600 dark:text-slate-300">
                    Adjuntos <span class="font-normal text-slate-400 dark:text-slate-500">(opcional)</span>
                  </label>
                  <span class="text-[10px] tabular-nums text-slate-400 dark:text-slate-500">
                    {{ adjuntos.length }}/{{ MAX_ADJUNTOS }}
                  </span>
                </div>
                <input
                  ref="fileInput"
                  type="file"
                  class="hidden"
                  multiple
                  accept=".png,.jpg,.jpeg,.webp,.pdf"
                  @change="onArchivosSeleccionados"
                />
                <button
                  type="button"
                  :disabled="adjuntos.length >= MAX_ADJUNTOS"
                  class="w-full inline-flex items-center justify-center gap-2 rounded-xl border-2 border-dashed px-3 py-3 text-[11px] font-bold disabled:opacity-50 disabled:cursor-not-allowed transition-colors cursor-pointer"
                  :class="arrastrando
                    ? 'border-amber-400 bg-amber-50 text-amber-700 dark:border-amber-600 dark:bg-amber-900/20 dark:text-amber-300'
                    : 'border-slate-300 dark:border-slate-700 bg-slate-50/60 dark:bg-slate-950/40 text-slate-500 dark:text-slate-400 hover:border-amber-400 hover:text-amber-600 dark:hover:border-amber-600 dark:hover:text-amber-400'"
                  @click="abrirSelectorArchivos"
                  @dragover.prevent="arrastrando = true"
                  @dragleave.prevent="arrastrando = false"
                  @drop.prevent="onDropArchivos"
                >
                  <UploadCloud class="w-4 h-4" />
                  {{ arrastrando ? 'Suelta los archivos aquí' : 'Adjuntar captura o PDF' }}
                </button>
                <p class="mt-1 text-[10px] text-slate-400 dark:text-slate-500">
                  Capturas PNG, JPG o WEBP y PDF · máximo {{ MAX_ADJUNTOS }} archivos de {{ MAX_ADJUNTO_MB }} MB ({{ MAX_TOTAL_ADJUNTOS_MB }} MB en total).
                </p>

                <ul v-if="adjuntos.length" class="mt-2 space-y-1.5">
                  <li
                    v-for="adjunto in adjuntos"
                    :key="adjunto.id"
                    class="flex items-center gap-2 rounded-xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-950/60 px-2.5 py-2"
                  >
                    <div class="w-7 h-7 rounded-lg bg-slate-100 dark:bg-slate-800 flex items-center justify-center shrink-0">
                      <ImageIcon v-if="esImagen(adjunto.file.type)" class="w-3.5 h-3.5 text-slate-500 dark:text-slate-400" />
                      <FileText v-else class="w-3.5 h-3.5 text-slate-500 dark:text-slate-400" />
                    </div>
                    <div class="min-w-0 flex-1">
                      <p class="text-[11px] font-bold text-slate-700 dark:text-slate-200 truncate">
                        {{ adjunto.file.name }}
                      </p>
                      <p class="text-[9px] text-slate-400 dark:text-slate-500">
                        {{ tamanoLegible(adjunto.file.size) }}
                      </p>
                    </div>
                    <button
                      type="button"
                      class="w-7 h-7 rounded-lg flex items-center justify-center text-slate-400 hover:text-rose-600 hover:bg-rose-50 dark:hover:bg-rose-900/20 transition-colors shrink-0 cursor-pointer"
                      aria-label="Quitar adjunto"
                      @click="quitarAdjunto(adjunto.id)"
                    >
                      <Trash2 class="w-3.5 h-3.5" />
                    </button>
                  </li>
                </ul>

                <p v-if="errorAdjuntos" class="mt-1.5 flex items-start gap-1.5 text-[10px] font-semibold text-rose-600 dark:text-rose-400">
                  <AlertTriangle class="w-3.5 h-3.5 shrink-0" />
                  {{ errorAdjuntos }}
                </p>
              </div>

              <div class="rounded-xl border border-slate-200 dark:border-slate-800 bg-slate-50 dark:bg-slate-950/60 p-3">
                <p class="flex items-center gap-1.5 text-[10px] font-black uppercase tracking-wide text-slate-400 dark:text-slate-500 mb-1.5">
                  <AlertTriangle class="w-3.5 h-3.5" />
                  Contexto que se adjuntará
                </p>
                <p class="text-[11px] text-slate-500 dark:text-slate-400 leading-relaxed">
                  Pantalla: <span class="font-semibold text-slate-600 dark:text-slate-300">{{ resumenFormulario.pantalla }}</span>
                  · Rol: <span class="font-semibold text-slate-600 dark:text-slate-300">{{ resumenFormulario.rol }}</span>
                  · Navegador detectado automáticamente.
                </p>
              </div>

              <p v-if="error" class="flex items-start gap-2 rounded-xl bg-rose-50 dark:bg-rose-900/20 border border-rose-200 dark:border-rose-800/60 px-3 py-2.5 text-[11px] font-semibold text-rose-700 dark:text-rose-300">
                <AlertTriangle class="w-4 h-4 shrink-0" />
                {{ error }}
              </p>
            </div>

            <div
              class="shrink-0 border-t border-slate-100 dark:border-slate-800 p-4 flex flex-col-reverse sm:flex-row gap-2"
              style="padding-bottom: calc(1rem + env(safe-area-inset-bottom))"
            >
              <button
                type="button"
                class="w-full sm:w-auto inline-flex items-center justify-center rounded-xl border-2 border-slate-200 dark:border-slate-700 bg-white dark:bg-slate-800 px-4 py-2.5 text-xs font-bold text-slate-600 dark:text-slate-300 hover:bg-slate-50 dark:hover:bg-slate-700 transition-colors cursor-pointer"
                @click="cerrar"
              >
                Cancelar
              </button>
              <button
                type="submit"
                :disabled="enviando"
                class="w-full sm:flex-1 inline-flex items-center justify-center gap-2 rounded-xl bg-gradient-to-r from-amber-500 to-orange-600 px-4 py-2.5 text-xs font-bold text-white shadow-md shadow-orange-500/20 hover:opacity-95 disabled:opacity-60 disabled:cursor-not-allowed transition-opacity cursor-pointer"
              >
                <Loader2 v-if="enviando" class="w-4 h-4 animate-spin" />
                <Send v-else class="w-4 h-4" />
                {{ enviando ? 'Enviando…' : 'Enviar reporte' }}
              </button>
            </div>
          </form>

          <!-- Historial -->
          <div v-else class="flex-1 flex flex-col min-h-0">
            <div class="flex-1 overflow-y-auto overscroll-contain px-3.5 sm:px-6 py-4 space-y-3">
              <div v-if="cargandoHistorial" class="py-10 flex flex-col items-center justify-center text-slate-400 dark:text-slate-500">
                <Loader2 class="w-6 h-6 animate-spin mb-2" />
                <p class="text-xs">Cargando tus reportes…</p>
              </div>

              <div v-else-if="errorHistorial" class="py-8 text-center">
                <p class="text-xs text-rose-600 dark:text-rose-400 mb-3">{{ errorHistorial }}</p>
                <button
                  type="button"
                  class="text-xs font-bold text-amber-600 dark:text-amber-400 hover:underline cursor-pointer"
                  @click="cargarHistorial(page)"
                >
                  Reintentar
                </button>
              </div>

              <div v-else-if="!historial.length" class="py-10 flex flex-col items-center text-center">
                <div class="w-14 h-14 rounded-2xl bg-slate-100 dark:bg-slate-800 flex items-center justify-center mb-3">
                  <MessageSquare class="w-7 h-7 text-slate-300 dark:text-slate-600" />
                </div>
                <p class="text-sm font-bold text-slate-700 dark:text-slate-200">Aún no enviaste reportes</p>
                <p class="text-[11px] text-slate-400 dark:text-slate-500 mt-1 max-w-xs">
                  Si algo no funciona, cuéntanos aquí y le haremos seguimiento.
                </p>
              </div>

              <template v-else>
                <article
                  v-for="reporte in historial"
                  :key="reporte.id"
                  class="rounded-xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-950/40 p-3.5"
                >
                <div class="flex flex-wrap items-start justify-between gap-2">
                  <div class="flex flex-1 items-start gap-2 min-w-0">
                    <div class="w-7 h-7 sm:w-8 sm:h-8 rounded-lg bg-slate-100 dark:bg-slate-800 flex items-center justify-center shrink-0">
                      <component :is="tipoIconos[reporte.tipo]" class="w-3.5 h-3.5 sm:w-4 sm:h-4 text-slate-500 dark:text-slate-400" />
                    </div>
                    <div class="min-w-0">
                      <p class="text-[11px] sm:text-xs font-bold text-slate-800 dark:text-slate-100 leading-snug break-words">
                        {{ reporte.asunto }}
                      </p>
                      <p class="text-[9px] sm:text-[10px] text-slate-400 dark:text-slate-500 mt-0.5 break-words">
                        {{ tipoLabels[reporte.tipo] }} · {{ formatFecha(reporte.fecha_creacion) }} · {{ ticket(reporte.id) }}
                      </p>
                    </div>
                  </div>
                  <span
                    class="inline-flex items-center gap-1 sm:gap-1.5 rounded-full border px-1.5 sm:px-2 py-0.5 text-[8px] sm:text-[9px] font-black uppercase tracking-wide shrink-0 whitespace-nowrap"
                    :class="estadoConfig[reporte.estado].badge"
                  >
                    <span class="w-1.5 h-1.5 rounded-full" :class="estadoConfig[reporte.estado].dot"></span>
                    {{ estadoConfig[reporte.estado].label }}
                  </span>
                </div>

                <p class="text-[10px] sm:text-[11px] text-slate-500 dark:text-slate-400 leading-relaxed mt-2.5 line-clamp-3 break-words">
                  {{ reporte.descripcion }}
                </p>

                <div v-if="reporte.adjuntos?.length" class="mt-2 flex flex-wrap gap-1.5">
                  <button
                    v-for="adjunto in reporte.adjuntos"
                    :key="adjunto.id"
                    type="button"
                    :disabled="descargandoId === adjunto.id"
                    class="inline-flex items-center gap-1 rounded-lg border border-slate-200 dark:border-slate-700 bg-slate-50 dark:bg-slate-800/60 px-2 py-1 text-[9px] font-bold text-slate-500 dark:text-slate-400 hover:border-amber-300 hover:text-amber-600 dark:hover:border-amber-700 dark:hover:text-amber-400 disabled:opacity-60 transition-colors cursor-pointer max-w-full min-[360px]:max-w-[180px]"
                    :title="adjunto.nombre_original"
                    @click="descargarAdjunto(adjunto)"
                  >
                    <Loader2 v-if="descargandoId === adjunto.id" class="w-3 h-3 animate-spin shrink-0" />
                    <Download v-else class="w-3 h-3 shrink-0" />
                    <span class="truncate">{{ adjunto.nombre_original }}</span>
                  </button>
                </div>

                <div
                  v-if="reporte.respuesta"
                  class="mt-2.5 rounded-lg bg-emerald-50/70 dark:bg-emerald-900/20 border border-emerald-200/70 dark:border-emerald-800/50 px-3 py-2"
                >
                  <p class="text-[9px] font-black uppercase tracking-wide text-emerald-600 dark:text-emerald-400 mb-0.5">
                    Respuesta del equipo DRE
                  </p>
                  <p class="text-[11px] text-slate-600 dark:text-slate-300 leading-relaxed">{{ reporte.respuesta }}</p>
                </div>
              </article>
              </template>

              <div v-if="pages > 1" class="flex items-center justify-between gap-2 pt-1">
                <button
                  type="button"
                  :disabled="page <= 1"
                  class="inline-flex items-center gap-1 rounded-lg border border-slate-200 dark:border-slate-700 px-2 sm:px-2.5 py-1.5 text-[9px] sm:text-[10px] font-bold text-slate-500 dark:text-slate-400 disabled:opacity-40 disabled:cursor-not-allowed hover:bg-slate-50 dark:hover:bg-slate-800 cursor-pointer"
                  @click="cambiarPagina(page - 1)"
                >
                  <ChevronLeft class="w-3.5 h-3.5" /> Anterior
                </button>
                <span class="text-[9px] sm:text-[10px] text-slate-400 dark:text-slate-500">{{ page }} / {{ pages }}</span>
                <button
                  type="button"
                  :disabled="page >= pages"
                  class="inline-flex items-center gap-1 rounded-lg border border-slate-200 dark:border-slate-700 px-2 sm:px-2.5 py-1.5 text-[9px] sm:text-[10px] font-bold text-slate-500 dark:text-slate-400 disabled:opacity-40 disabled:cursor-not-allowed hover:bg-slate-50 dark:hover:bg-slate-800 cursor-pointer"
                  @click="cambiarPagina(page + 1)"
                >
                  Siguiente <ChevronRight class="w-3.5 h-3.5" />
                </button>
              </div>
            </div>

            <div class="shrink-0 border-t border-slate-100 dark:border-slate-800 p-4">
              <button
                type="button"
                class="w-full inline-flex items-center justify-center gap-2 rounded-xl bg-gradient-to-r from-amber-500 to-orange-600 px-4 py-2.5 text-xs font-bold text-white shadow-md shadow-orange-500/20 hover:opacity-95 transition-opacity cursor-pointer"
                @click="nuevoReporte"
              >
                <MessageSquareWarning class="w-4 h-4" />
                Enviar un nuevo reporte
              </button>
            </div>
          </div>
        </div>
      </div>
    </Transition>
  </Teleport>
</template>
