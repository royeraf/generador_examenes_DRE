<script setup lang="ts">
import { shallowRef, ref, computed, onMounted, onUnmounted, watch, nextTick } from 'vue';

// import Sistematizador from '../generador/components/Sistematizador.vue';
import { useLectoSistem } from './composables/useLectoSistem';
import { useExamHistory } from './composables/useExamHistory';
import { showDeleteConfirm, Toast } from '../../shared/utils/swal';
import { desempenosService, asignacionesService, codigosClaseService } from '../../shared/services/api';
import { construirFechaISO, formatFechaHora } from '../../shared/utils/dateUtils';
import type { AsignacionPayload, CodigoClase } from '../../shared/services/api';
import {
  Sparkles, LayoutGrid, History, Trash2,
  GraduationCap, FileText, Loader2, X,
  CloudUpload, Plus, Hash, Target,
  Eye, Send, PanelLeft, BookOpen, MoreVertical,
  Lightbulb, UserRound, Link2, AlertTriangle, Maximize2, ArrowUp
} from 'lucide-vue-next';

import Checkbox from '../../shared/components/Checkbox.vue';
import ComboBox from '../../shared/components/ComboBox.vue';
import BaseButton from '../../shared/components/BaseButton.vue';
import FileTypeIcon from '../../shared/components/FileTypeIcon.vue';
import UploadStatus from '../../shared/components/UploadStatus.vue';
import FilePreviewModal from '../../shared/components/FilePreviewModal.vue';
import { useFilePreview } from '../../shared/composables/useFilePreview';
import LectoSistemDesempenos from './components/LectoSistemDesempenos.vue';
import LectoSistemResults from './components/LectoSistemResults.vue';
import LectoSistemTextoDropzone from './components/LectoSistemTextoDropzone.vue';
import ExamPreviewModal from './components/ExamPreviewModal.vue';
import Navbar from '../../shared/components/Navbar.vue';
import type { ExamenHistoryEntry } from '../../shared/types';


const {
  grados,
  desempenos,
  selectedGradoId,
  selectedDesempenoIds,
  selectedNivelDificultad,
  nivelesDificultad,
  cantidadPreguntas,
  useTextoBase,
  textosBase,
  textosBaseStatus,
  addTexto,
  removeTexto,
  handleFileUploadAt,
  clearFilesAt,
  getSourceFiles,
  loading,
  loadingDesempenos,
  loadingGrados,
  descargandoWord,
  error,
  resultado,
  showResults,
  activeTab,
  selectedDesempenosCount,
  gradoOptions,
  loadInitialData,
  generarPreguntas,
  descargarExamenWord,
  selectAllCapacidad,
  deselectAllCapacidad,
  activeCapacidadTab,
  desempenosPorCapacidad,
  selectedTipoTextual,
  selectedFormatoTextual,
  tipoTextualOptions,
  formatoTextualOptions,
  temaLectura,
  cantidadLiteral,
  cantidadInferencial,
  cantidadCritico,
  isBreakdownValid,
  totalBreakdown
} = useLectoSistem();

const {
  history,
  loadingHistory,
  fetchError,
  fetchHistory,
  saveExam,
  getFullExam,
  removeExam,
  loadingDelete,
} = useExamHistory();


// // Provide for Sistematizador linkage
// const examForSistematizador = shallowRef<{ tablaRespuestas: FilaTablaRespuestas[]; gradoId: number | null } | null>(null);
// provide('examForSistematizador', examForSistematizador);


const previewEntry = shallowRef<ExamenHistoryEntry | null>(null);
const openMenuId = ref<string | null>(null);
const openClearMenu = ref(false);
function closeHistoryMenu() {
  openMenuId.value = null;
  openClearMenu.value = false;
}
const { previewFile, previewUrl, isPreviewOpen, openPreview, closePreview } = useFilePreview();

function openTextoPreview(textoIdx: number, fileIdx: number) {
  const texto = textosBase.value[textoIdx];
  const file = texto ? getSourceFiles(texto.id)?.[fileIdx] : null;
  if (file) openPreview(file);
}

function openTextoPreviewById(textoId: number, fileIdx: number) {
  const textoIdx = textosBase.value.findIndex((t) => t.id === textoId);
  if (textoIdx >= 0) openTextoPreview(textoIdx, fileIdx);
}const loadingPreview = shallowRef<string | null>(null);
// const loadingLink = shallowRef<string | null>(null);
const loadingWordDownload = shallowRef<string | null>(null);
const downloadingPreviewWord = ref(false);

// Compositor tipo chat para el tema de la lectura generada con IA.
const temaTextareaRef = ref<HTMLTextAreaElement | null>(null);
const showTemaModal = ref(false);

function resizeTemaTextarea() {
  const el = temaTextareaRef.value;
  if (!el) return;
  el.style.height = 'auto';
  el.style.height = `${Math.min(el.scrollHeight, 360)}px`;
}

function onEscapeTemaModal(event: KeyboardEvent) {
  if (event.key === 'Escape' && showTemaModal.value) {
    showTemaModal.value = false;
  }
}

watch(temaLectura, () => {
  nextTick(resizeTemaTextarea);
});

watch(showTemaModal, (abierto) => {
  if (abierto) nextTick(resizeTemaTextarea);
});

watch(useTextoBase, (usaTextos) => {
  if (usaTextos) showTemaModal.value = false;
});

// Asignar examen modal
const showTextosModal = shallowRef(false);
const asignarModal = ref<{ examenId: number } | null>(null);
const codigosClaseLecto = ref<CodigoClase[]>([]);
const loadingAulas = ref(false);
const codigoClaseIdLecto = ref<number | null>(null);
const codigoClaseSeleccionadoLecto = computed(() =>
  codigosClaseLecto.value.find(c => c.id === codigoClaseIdLecto.value) ?? null
);
const asignarForm = ref({
  duracion_minutos: '',
  fecha: '',
  hora_inicio: '',
  hora_fin: '',
  mezclar_preguntas: true,
  mezclar_alternativas: true,
});
const loadingAsignar = ref(false);

async function abrirAsignar(entry: ExamenHistoryEntry) {
  asignarModal.value = { examenId: parseInt(entry.id) };
  codigoClaseIdLecto.value = null;
  asignarForm.value = {
    duracion_minutos: '',
    fecha: '',
    hora_inicio: '',
    hora_fin: '',
    mezclar_preguntas: true,
    mezclar_alternativas: true,
  };
  loadingAulas.value = true;
  try {
    codigosClaseLecto.value = (await codigosClaseService.getAll()).filter(a => a.is_active);
  } catch {
    codigosClaseLecto.value = [];
  } finally {
    loadingAulas.value = false;
  }
}

// construirFechaISO importado de shared/utils/dateUtils

async function confirmarAsignar() {
  if (!asignarModal.value) return;
  if (!codigoClaseIdLecto.value) {
    Toast.fire({ icon: 'error', title: 'Selecciona un aula' });
    return;
  }
  if ((asignarForm.value.fecha || asignarForm.value.hora_inicio || asignarForm.value.hora_fin)
    && (!asignarForm.value.fecha || !asignarForm.value.hora_inicio || !asignarForm.value.hora_fin)) {
    Toast.fire({ icon: 'error', title: 'Completa fecha, hora de inicio y hora de fin' });
    return;
  }
  loadingAsignar.value = true;
  try {
    const payload: AsignacionPayload = {
      tipo_examen: 'lectura',
      examen_id: asignarModal.value.examenId,
      codigo_clase_id: codigoClaseIdLecto.value,
      duracion_minutos: asignarForm.value.duracion_minutos ? parseInt(asignarForm.value.duracion_minutos) : null,
      fecha_inicio: construirFechaISO(asignarForm.value.fecha, asignarForm.value.hora_inicio),
      fecha_fin: construirFechaISO(asignarForm.value.fecha, asignarForm.value.hora_fin),
      mezclar_preguntas: asignarForm.value.mezclar_preguntas,
      mezclar_alternativas: asignarForm.value.mezclar_alternativas,
    };
    await asignacionesService.asignar(payload);
    asignarModal.value = null;
    Toast.fire({ icon: 'success', title: 'Examen asignado correctamente' });
  } catch (e: any) {
    Toast.fire({ icon: 'error', title: e.response?.data?.detail ?? 'Error al asignar' });
  } finally {
    loadingAsignar.value = false;
  }
}

// Auto-save exams to history
watch(resultado, async (newVal) => {
  if (newVal) {
    const grado = grados.value.find(g => g.id === selectedGradoId.value);
    await saveExam(newVal, grado?.nombre || newVal.grado, {
      grado_id: selectedGradoId.value,
      nivel_dificultad: selectedNivelDificultad.value,
      modelo: 'gemini'
    });
  }
});

// Refrescar historial cada vez que el usuario cambia a esa pestaña
watch(activeTab, (tab) => {
  if (tab === 'historial') {
    fetchHistory();
  }
});

// // Vincular with sistematizador
// function vincularConSistematizador() {
//   if (resultado.value?.examen.tabla_respuestas) {
//     examForSistematizador.value = {
//       tablaRespuestas: resultado.value.examen.tabla_respuestas,
//       gradoId: selectedGradoId.value,
//     };
//     activeTab.value = 'sistematizador';
//   }
// }

// async function vincularDesdeHistorial(index: number) {
//   const summaryEntry = history.value[index];
//   if (!summaryEntry) return;
//   loadingLink.value = summaryEntry.id;
//   const fullEntry = await getFullExam(summaryEntry.id);
//   loadingLink.value = null;
//   if (fullEntry?.resultado.examen.tabla_respuestas) {
//     examForSistematizador.value = {
//       tablaRespuestas: fullEntry.resultado.examen.tabla_respuestas,
//       gradoId: fullEntry.gradoId,
//     };
//     activeTab.value = 'sistematizador';
//   }
// }

async function cargarExamen(index: number) {
  const summaryEntry = history.value[index];
  if (!summaryEntry) return;

  // Set partial entry to open modal immediately
  previewEntry.value = summaryEntry;
  loadingPreview.value = summaryEntry.id;

  const fullEntry = await getFullExam(summaryEntry.id);
  loadingPreview.value = null;

  if (fullEntry) {
    previewEntry.value = fullEntry;
  }
}

// function onPreviewVincular() {
//   if (previewEntry.value?.resultado.examen.tabla_respuestas) {
//     examForSistematizador.value = {
//       tablaRespuestas: previewEntry.value.resultado.examen.tabla_respuestas,
//       gradoId: previewEntry.value.gradoId,
//     };
//     previewEntry.value = null;
//     activeTab.value = 'sistematizador';
//   }
// }

async function onPreviewEliminar() {
  if (!previewEntry.value) return;
  const confirmed = await showDeleteConfirm('¿Eliminar este examen?', 'Se eliminará de la base de datos');
  if (confirmed) {
    await removeExam(previewEntry.value.id);
    previewEntry.value = null;
    Toast.fire({ icon: 'success', title: 'Examen eliminado' });
  }
}

async function confirmarEliminar(id: string) {
  const confirmed = await showDeleteConfirm('¿Eliminar este examen?', 'Se eliminará de la base de datos');
  if (confirmed) {
    await removeExam(id);
    Toast.fire({ icon: 'success', title: 'Examen eliminado' });
  }
}

function clampBreakdownValue(value: number): number {
  if (Number.isNaN(value)) return 0;
  return Math.min(Number(cantidadPreguntas.value), Math.max(0, Math.round(value)));
}

async function onGenerarPreguntas() {
  if (loading.value) return;
  if (!isDesktop.value) {
    mobileTab.value = 'results';
  }
  await generarPreguntas();
}

function enviarTemaDesdeModal() {
  if (loading.value || !temaLectura.value.trim()) return;
  void onGenerarPreguntas();
  // Si la validación falló (sin grado, sin desempeños...), el modal queda
  // abierto para mostrar el error; si todo está bien, se cierra y se ven los
  // resultados.
  if (!error.value) {
    showTemaModal.value = false;
  }
}

onMounted(() => {
  window.addEventListener('keydown', onEscapeTemaModal);
});

onUnmounted(() => {
  window.removeEventListener('keydown', onEscapeTemaModal);
});

async function confirmarLimpiarHistorial() {
  const confirmed = await showDeleteConfirm('¿Limpiar todo el historial?', 'Se eliminarán todos los exámenes guardados');
  if (!confirmed) return;
  const ids = history.value.map(e => e.id);
  await Promise.allSettled(ids.map(id => removeExam(id)));
  await fetchHistory();
  Toast.fire({ icon: 'success', title: 'Historial limpiado' });
}

// formatFechaHora importado de shared/utils/dateUtils

async function descargarWordHistorial(index: number) {
  const summaryEntry = history.value[index];
  if (!summaryEntry) return;

  loadingWordDownload.value = summaryEntry.id;
  try {
    const fullEntry = await getFullExam(summaryEntry.id);
    if (fullEntry?.resultado.examen) {
      await desempenosService.descargarWord(fullEntry.resultado.examen, fullEntry.resultado.grado);
    }
  } catch (e) {
    Toast.fire({ icon: 'error', title: 'Error al descargar Word' });
    console.error('Error descarga Word historial:', e);
  } finally {
    loadingWordDownload.value = null;
  }
}

async function descargarWordDesdePreview() {
  if (!previewEntry.value) return;

  downloadingPreviewWord.value = true;
  try {
    let entry = previewEntry.value;
    // Si no tiene preguntas cargadas, fetch full
    if (!entry.resultado.examen.preguntas?.length) {
      const fullEntry = await getFullExam(entry.id);
      if (fullEntry) entry = fullEntry;
    }
    await desempenosService.descargarWord(entry.resultado.examen, entry.resultado.grado);
  } catch (e) {
    Toast.fire({ icon: 'error', title: 'Error al descargar Word' });
    console.error('Error descarga Word preview:', e);
  } finally {
    downloadingPreviewWord.value = false;
  }
}



// Resizing logic
const isDesktop = ref(window.innerWidth >= 1024);
const col1Width = ref(320);
const col3Width = ref(350);
const mobileTab = ref<'config' | 'results' | 'desempenos'>('config');
const configCollapsed = shallowRef(false);
const desempenosCollapsed = shallowRef(false);

const isDraggingCol1 = ref(false);
const isDraggingCol3 = ref(false);

const onMouseDownCol1 = () => {
  isDraggingCol1.value = true;
  document.body.style.cursor = 'col-resize';
  window.addEventListener('mousemove', onMouseMove);
  window.addEventListener('mouseup', onMouseUp);
};

const onMouseDownCol3 = () => {
  isDraggingCol3.value = true;
  document.body.style.cursor = 'col-resize';
  window.addEventListener('mousemove', onMouseMove);
  window.addEventListener('mouseup', onMouseUp);
};

const onMouseMove = (e: MouseEvent) => {
  if (isDraggingCol1.value) {
    let newWidth = e.clientX - 16;
    if (newWidth < 250) newWidth = 250;
    if (newWidth > 600) newWidth = 600;
    col1Width.value = newWidth;
  }
  if (isDraggingCol3.value) {
    let newWidth = window.innerWidth - e.clientX - 16;
    if (newWidth < 250) newWidth = 250;
    if (newWidth > 700) newWidth = 700;
    col3Width.value = newWidth;
  }
};

const onMouseUp = () => {
  isDraggingCol1.value = false;
  isDraggingCol3.value = false;
  document.body.style.cursor = '';
  window.removeEventListener('mousemove', onMouseMove);
  window.removeEventListener('mouseup', onMouseUp);
};

onUnmounted(() => {
  const onResizeWindow = () => { isDesktop.value = window.innerWidth >= 1024; };
  window.addEventListener('resize', onResizeWindow);
  window.removeEventListener('mousemove', onMouseMove);
  window.removeEventListener('mouseup', onMouseUp);
  document.removeEventListener('click', closeHistoryMenu);
});

onMounted(async () => {
  window.addEventListener('resize', () => isDesktop.value = window.innerWidth >= 1024);
  document.addEventListener('click', closeHistoryMenu);
  await loadInitialData();
  await fetchHistory();
});
</script>

<template>
  <div class="h-screen flex flex-col overflow-hidden bg-slate-50 dark:bg-slate-950 text-slate-700 dark:text-slate-200 font-sans">
    
    <Navbar title="LectoSistem" subtitle="Comprensión lectora con IA" :show-home="true">
      <template #center>
        <div class="flex items-center bg-white dark:bg-slate-800 rounded-full p-1 border border-slate-300 dark:border-slate-700 shadow-sm overflow-x-auto flex-nowrap [scrollbar-width:none] [&::-webkit-scrollbar]:hidden">
          <button @click="activeTab = 'generador'" class="shrink-0 px-3 sm:px-4 py-1.5 rounded-full text-xs font-medium transition-all cursor-pointer" :class="activeTab === 'generador' ? 'bg-teal-500 text-white shadow' : 'text-slate-500 dark:text-slate-400 hover:text-slate-800 dark:hover:text-white'">Generador</button>
          <button @click="activeTab = 'historial'" class="shrink-0 px-3 sm:px-4 py-1.5 rounded-full text-xs font-medium transition-all flex items-center gap-1.5 cursor-pointer" :class="activeTab === 'historial' ? 'bg-teal-500 text-white shadow' : 'text-slate-500 dark:text-slate-400 hover:text-slate-800 dark:hover:text-white'">Historial <span v-if="history.length" class="text-[10px] bg-slate-200 dark:bg-slate-700 text-slate-800 dark:text-white px-1.5 rounded-full">{{ history.length }}</span></button>
        </div>
      </template>
    </Navbar>

    <!-- Content wrapper -->
    <div class="flex-1 min-h-0 flex flex-col p-2 sm:p-4 pt-0 gap-2">
      
      <!-- ══════════════════════════════════════════
           GENERADOR TAB
      ══════════════════════════════════════════ -->
      <div v-show="activeTab === 'generador'" class="flex-1 min-h-0 flex flex-col lg:flex-row gap-2">
        <!-- Mobile Navigation (Top) -->
        <div v-show="!isDesktop" class="shrink-0 flex items-center justify-around bg-white dark:bg-slate-800 rounded-xl border border-slate-300 dark:border-slate-700 p-1 mb-1">
          <button @click="mobileTab = 'config'" class="flex-1 py-2 flex flex-col items-center justify-center gap-1 rounded-lg transition-colors cursor-pointer" :class="mobileTab === 'config' ? 'text-slate-800 dark:text-white bg-slate-100 dark:bg-slate-800/50' : 'text-slate-500'">
            <LayoutGrid class="w-5 h-5" />
            <span class="text-[10px] font-medium">Configuración</span>
          </button>
          <button @click="mobileTab = 'desempenos'" class="flex-1 py-2 flex flex-col items-center justify-center gap-1 rounded-lg transition-colors cursor-pointer" :class="mobileTab === 'desempenos' ? 'text-slate-800 dark:text-white bg-slate-100 dark:bg-slate-800/50' : 'text-slate-500'">
            <Target class="w-5 h-5" />
            <span class="text-[10px] font-medium">Desempeños</span>
          </button>
          <button @click="mobileTab = 'results'" class="flex-1 py-2 flex flex-col items-center justify-center gap-1 rounded-lg transition-colors cursor-pointer" :class="mobileTab === 'results' ? 'text-slate-800 dark:text-white bg-slate-100 dark:bg-slate-800/50' : 'text-slate-500'">
            <Sparkles class="w-5 h-5" />
            <span class="text-[10px] font-medium">Examen</span>
          </button>
        </div>
        
        <!-- COLUMN 1: Configuración -->
        <aside v-show="isDesktop || mobileTab === 'config'" class="flex-1 lg:flex-none shrink-0 bg-white dark:bg-slate-800 rounded-xl flex flex-col overflow-hidden border border-slate-300 dark:border-slate-700 relative transition-all duration-200" :style="isDesktop ? { width: configCollapsed ? '88px' : col1Width + 'px' } : {}">
          <div class="h-14 px-3 border-b border-slate-300 dark:border-slate-700 flex items-center shrink-0" :class="configCollapsed ? 'justify-center' : 'justify-between'">
            <h2 v-show="!configCollapsed" class="text-sm font-medium text-slate-800 dark:text-white flex items-center gap-2 pl-1">Configuración</h2>
            <button v-if="isDesktop" @click="configCollapsed = !configCollapsed" class="p-1.5 rounded-lg text-slate-400 hover:text-slate-600 dark:hover:text-slate-200 hover:bg-slate-100 dark:hover:bg-slate-700 transition-colors shrink-0 cursor-pointer" :title="configCollapsed ? 'Expandir' : 'Colapsar'">
              <PanelLeft class="w-4 h-4" />
            </button>
          </div>
          <!-- Resumen colapsado -->
          <div v-if="configCollapsed && isDesktop" class="flex-1 flex flex-col items-center gap-3 py-4 overflow-hidden">
            <template v-if="selectedGradoId">
              <div class="flex flex-col items-center gap-1 w-full px-2">
                <GraduationCap class="w-3.5 h-3.5 text-slate-400 shrink-0" />
                <span class="text-[9px] text-slate-600 dark:text-slate-300 text-center leading-tight w-full truncate">
                  {{ gradoOptions.find((g: any) => g.id === selectedGradoId)?.label ?? '—' }}
                </span>
              </div>
              <div class="w-8 h-px bg-slate-200 dark:bg-slate-700 shrink-0" />
            </template>
            <div class="flex flex-col items-center gap-1 shrink-0">
              <Target class="w-3.5 h-3.5 text-slate-400" />
              <span class="text-[9px] font-semibold"
                :class="selectedNivelDificultad === 'basico' ? 'text-green-500' : selectedNivelDificultad === 'avanzado' ? 'text-red-500' : 'text-amber-500'">
                {{ selectedNivelDificultad === 'basico' ? 'Bás' : selectedNivelDificultad === 'intermedio' ? 'Int' : 'Ava' }}
              </span>
            </div>
            <template v-if="selectedTipoTextual">
              <div class="w-8 h-px bg-slate-200 dark:bg-slate-700 shrink-0" />
              <div class="flex flex-col items-center gap-1 w-full px-2">
                <FileText class="w-3.5 h-3.5 text-slate-400 shrink-0" />
                <span class="text-[9px] text-slate-600 dark:text-slate-300 text-center leading-tight w-full truncate">
                  {{ tipoTextualOptions.find((t: any) => t.id === selectedTipoTextual)?.label ?? '' }}
                </span>
              </div>
            </template>
            <div class="w-8 h-px bg-slate-200 dark:bg-slate-700 shrink-0" />
            <div class="flex flex-col items-center gap-1 shrink-0" :title="useTextoBase ? 'Lectura: Textos propios' : 'Lectura: Generada por IA'">
              <component :is="useTextoBase ? FileText : Sparkles" class="w-3.5 h-3.5 text-teal-500" />
              <span class="text-[9px] text-slate-600 dark:text-slate-300 text-center leading-tight">
                {{ useTextoBase ? 'Propio' : 'IA' }}
              </span>
            </div>
            <template v-if="selectedDesempenosCount > 0">
              <div class="w-8 h-px bg-slate-200 dark:bg-slate-700 shrink-0" />
              <div class="flex flex-col items-center gap-1 shrink-0">
                <Hash class="w-3.5 h-3.5 text-slate-400" />
                <span class="text-[11px] font-bold text-teal-500">{{ selectedDesempenosCount }}</span>
              </div>
            </template>
          </div>

          <div v-show="!configCollapsed" class="flex-1 overflow-y-auto custom-scrollbar p-4 space-y-6">
            
            <div class="space-y-3">
              <label class="text-[11px] font-semibold text-slate-500 dark:text-slate-400 uppercase tracking-wider flex items-center gap-2"><GraduationCap class="w-3.5 h-3.5"/> Público Objetivo</label>
              <div v-if="loadingGrados" class="h-10 bg-slate-50 dark:bg-slate-950 rounded-xl animate-pulse"></div>
              <ComboBox v-else v-model="selectedGradoId" :options="gradoOptions" placeholder="Seleccionar grado..." />
              
              <div class="flex p-1 bg-slate-50 dark:bg-slate-950 rounded-xl border border-slate-300 dark:border-slate-700">
                <button v-for="nivel in nivelesDificultad" :key="nivel.id" @click="selectedNivelDificultad = nivel.id"
                  class="flex-1 flex justify-center py-1.5 rounded-lg text-xs font-medium transition-all cursor-pointer"
                  :class="selectedNivelDificultad === nivel.id ? 'bg-teal-500 dark:bg-teal-600 text-white shadow-sm dark:shadow-none' : 'text-slate-500 dark:text-slate-400 hover:text-slate-700 dark:text-slate-200'">
                  {{ nivel.nombre }}
                </button>
              </div>
            </div>

            <div class="space-y-3">
              <label class="text-[11px] font-semibold text-slate-500 dark:text-slate-400 uppercase tracking-wider flex items-center gap-2"><FileText class="w-3.5 h-3.5"/> Contenido</label>
              <select v-model="selectedTipoTextual" class="w-full bg-slate-50 dark:bg-slate-700 border border-slate-300 dark:border-slate-600 rounded-xl py-2.5 px-3.5 text-xs font-bold text-slate-700 dark:text-slate-200 outline-none focus:ring-2 focus:ring-teal-500/50 focus:border-teal-500 transition-all appearance-none cursor-pointer">
                <option :value="null">Tipo textual...</option>
                <option v-for="opt in tipoTextualOptions" :key="opt.id" :value="opt.id">{{ opt.label }}</option>
              </select>
              <select v-model="selectedFormatoTextual" class="w-full bg-slate-50 dark:bg-slate-700 border border-slate-300 dark:border-slate-600 rounded-xl py-2.5 px-3.5 text-xs font-bold text-slate-700 dark:text-slate-200 outline-none focus:ring-2 focus:ring-teal-500/50 focus:border-teal-500 transition-all appearance-none cursor-pointer">
                <option :value="null">Formato textual...</option>
                <option v-for="opt in formatoTextualOptions" :key="opt.id" :value="opt.id">{{ opt.label }}</option>
              </select>
              
              <!-- Selector de Origen de la Lectura -->
              <div class="space-y-2.5 pt-2">
                <label class="text-[11px] font-semibold text-slate-500 dark:text-slate-400 uppercase tracking-wider flex items-center gap-2">
                  <BookOpen class="w-3.5 h-3.5"/> Origen de la lectura
                </label>

                <!-- Selector Segmentado de 2 opciones -->
                <div class="flex p-1 bg-slate-50 dark:bg-slate-950 rounded-xl border border-slate-300 dark:border-slate-700">
                  <button
                    type="button"
                    @click="useTextoBase = false"
                    class="flex-1 flex items-center justify-center gap-1.5 py-1.5 px-2 rounded-lg text-xs font-bold transition-all cursor-pointer"
                    :class="!useTextoBase
                      ? 'bg-teal-500 dark:bg-teal-600 text-white shadow-sm dark:shadow-none'
                      : 'text-slate-500 dark:text-slate-400 hover:text-slate-700 dark:hover:text-slate-200'"
                  >
                    <Sparkles class="w-3.5 h-3.5 shrink-0" />
                    <span>Generar con IA</span>
                  </button>
                  <button
                    type="button"
                    @click="useTextoBase = true"
                    class="flex-1 flex items-center justify-center gap-1.5 py-1.5 px-2 rounded-lg text-xs font-bold transition-all cursor-pointer"
                    :class="useTextoBase
                      ? 'bg-teal-500 dark:bg-teal-600 text-white shadow-sm dark:shadow-none'
                      : 'text-slate-500 dark:text-slate-400 hover:text-slate-700 dark:hover:text-slate-200'"
                  >
                    <FileText class="w-3.5 h-3.5 shrink-0" />
                    <span>Usar mis textos</span>
                  </button>
                </div>

                <!-- Acceso al chat de tema (modal) -->
                <div v-if="!useTextoBase" class="space-y-2.5">
                  <button
                    type="button"
                    @click="showTemaModal = true"
                    class="w-full text-left rounded-2xl border border-slate-300 dark:border-slate-700 bg-white dark:bg-slate-900 p-3 shadow-sm hover:border-teal-400 dark:hover:border-teal-500 hover:shadow-md transition-all group cursor-pointer"
                  >
                    <div class="flex items-center gap-2.5">
                      <div class="w-9 h-9 rounded-full bg-gradient-to-br from-teal-400 to-emerald-500 text-white flex items-center justify-center shrink-0 shadow-sm group-hover:scale-105 transition-transform">
                        <Sparkles class="w-4 h-4" />
                      </div>
                      <div class="flex-1 min-w-0">
                        <div class="flex items-center justify-between gap-2">
                          <p class="text-xs font-bold text-slate-700 dark:text-slate-200">Tema de la lectura</p>
                          <Maximize2 class="w-3.5 h-3.5 text-slate-400 group-hover:text-teal-500 shrink-0 transition-colors" />
                        </div>
                        <p class="text-[10px] text-slate-500 dark:text-slate-400 truncate mt-0.5">
                          {{ temaLectura.trim() || 'Describe el tema con la IA' }}
                        </p>
                      </div>
                    </div>
                  </button>

                  <p class="text-[10px] text-slate-500 dark:text-slate-400 leading-relaxed">
                    La lectura se marcará como <span class="font-bold">Generado por el sistema</span>.
                  </p>

                  <p v-if="error" class="flex items-start gap-1.5 text-[10px] text-red-500 dark:text-red-400 leading-relaxed">
                    <AlertTriangle class="w-3 h-3 shrink-0 mt-0.5" /> {{ error }}
                  </p>
                </div>

                <!-- Panel interactivo: Modo Usar mis textos (Dropzone sugerente) -->
                <div v-else>
                  <div class="mb-2.5 p-3 bg-slate-50 dark:bg-slate-950 border border-slate-300 dark:border-slate-700 rounded-xl">
                    <p class="text-[10px] text-slate-500 dark:text-slate-400 leading-relaxed">
                      Agrega el <span class="font-bold">autor</span> y la <span class="font-bold">fuente</span> de cada lectura desde el gestor de textos. Si los dejas vacíos, la IA intentará detectarlos; si no los encuentra, se citará el <span class="font-bold">nombre del archivo subido</span>.
                    </p>
                  </div>
                  <LectoSistemTextoDropzone
                    :textos-base="textosBase"
                    :status="textosBaseStatus"
                    :get-preview-files="getSourceFiles"
                    @open-modal="showTextosModal = true"
                    @preview="openTextoPreviewById"
                  />
                </div>
              </div>
            </div>

            <div class="space-y-4">
              <div class="flex items-center justify-between">
                <label class="text-[11px] font-semibold text-slate-500 dark:text-slate-400 uppercase tracking-wider flex items-center gap-2"><Hash class="w-3.5 h-3.5"/> Distribución</label>
                <span class="text-xs font-bold" :class="isBreakdownValid ? 'text-emerald-400' : 'text-red-400'">{{ totalBreakdown }}/{{ cantidadPreguntas }}</span>
              </div>
              
              <div class="flex items-center gap-3 bg-slate-50 dark:bg-slate-950 p-3 rounded-xl border border-slate-300 dark:border-slate-700">
                <span class="text-xs font-medium text-slate-500 dark:text-slate-400">Total</span>
                <input type="range" v-model.number="cantidadPreguntas" min="3" max="20" class="flex-1 h-1 bg-slate-200 dark:bg-slate-700 rounded-full appearance-none accent-teal-500" />
                <span class="w-6 text-center text-sm font-bold text-slate-800 dark:text-white">{{ cantidadPreguntas }}</span>
              </div>

              <div class="grid grid-cols-3 gap-2">
                 <div v-for="({ label, val, dec, inc, set }) in [
                  { label: 'Literal', val: cantidadLiteral, dec: () => cantidadLiteral = Math.max(0, cantidadLiteral - 1), inc: () => cantidadLiteral = Math.min(cantidadPreguntas, cantidadLiteral + 1), set: (v: number) => cantidadLiteral = v },
                  { label: 'Inferencial', val: cantidadInferencial, dec: () => cantidadInferencial = Math.max(0, cantidadInferencial - 1), inc: () => cantidadInferencial = Math.min(cantidadPreguntas, cantidadInferencial + 1), set: (v: number) => cantidadInferencial = v },
                  { label: 'Crítico', val: cantidadCritico, dec: () => cantidadCritico = Math.max(0, cantidadCritico - 1), inc: () => cantidadCritico = Math.min(cantidadPreguntas, cantidadCritico + 1), set: (v: number) => cantidadCritico = v },
                ]" :key="label" class="bg-slate-50 dark:bg-slate-950 rounded-xl border border-slate-300 dark:border-slate-700 flex flex-col items-center overflow-hidden p-1.5">
                   <span class="text-[10px] font-medium text-slate-500 dark:text-slate-400 mb-1.5">{{ label }}</span>
                   <div class="flex items-center w-full justify-between gap-1">
                     <button @click="dec()" class="w-5 h-5 shrink-0 flex items-center justify-center text-slate-500 dark:text-slate-400 hover:text-slate-800 dark:text-white bg-slate-100 dark:bg-slate-800/50 rounded-md hover:bg-slate-200 dark:bg-slate-200 dark:bg-slate-700/50 cursor-pointer">-</button>
                     <input type="number" inputmode="numeric" min="0" :max="cantidadPreguntas" :value="val"
                       @change="set(clampBreakdownValue(($event.target as HTMLInputElement).valueAsNumber))"
                       @keydown.enter="($event.target as HTMLInputElement).blur()"
                       @focus="($event.target as HTMLInputElement).select()"
                       class="w-9 min-w-0 text-center text-xs font-bold text-slate-800 dark:text-white bg-transparent border border-transparent hover:border-slate-300 dark:hover:border-slate-600 focus:border-teal-500 rounded-md outline-none focus:ring-1 focus:ring-teal-500/40 py-0.5 [appearance:textfield] [&::-webkit-outer-spin-button]:appearance-none [&::-webkit-inner-spin-button]:appearance-none" />
                     <button @click="inc()" class="w-5 h-5 shrink-0 flex items-center justify-center text-slate-500 dark:text-slate-400 hover:text-slate-800 dark:text-white bg-slate-100 dark:bg-slate-800/50 rounded-md hover:bg-slate-200 dark:bg-slate-200 dark:bg-slate-700/50 cursor-pointer">+</button>
                   </div>
                 </div>
              </div>
            </div>

          </div>
        </aside>

        <!-- Splitter 1 -->
        <div v-if="!configCollapsed" class="hidden lg:flex w-2 cursor-col-resize shrink-0 hover:bg-slate-100 dark:bg-slate-800/50 items-center justify-center rounded transition-colors group" @mousedown.prevent="onMouseDownCol1">
          <div class="w-1 h-6 bg-white/20 rounded-full group-hover:bg-sky-500/50 transition-colors"></div>
        </div>

        <!-- COLUMN 2: Resultados -->
        <main v-show="isDesktop || mobileTab === 'results'" class="flex-1 min-w-0 bg-white dark:bg-slate-800 rounded-xl border border-slate-300 dark:border-slate-700 flex flex-col overflow-hidden relative">
          <LectoSistemResults :resultado="resultado" :loading="loading" :show-results="showResults" :descargando-word="descargandoWord" :fill-height="true" @descargar-word="descargarExamenWord" />
        </main>

        <!-- Splitter 2 -->
        <div v-if="!desempenosCollapsed" class="hidden lg:flex w-2 cursor-col-resize shrink-0 hover:bg-slate-100 dark:bg-slate-800/50 items-center justify-center rounded transition-colors group" @mousedown.prevent="onMouseDownCol3">
          <div class="w-1 h-6 bg-white/20 rounded-full group-hover:bg-sky-500/50 transition-colors"></div>
        </div>

        <!-- COLUMN 3: Desempeños -->
        <aside v-show="isDesktop || mobileTab === 'desempenos'" class="flex-1 lg:flex-none shrink-0 bg-white dark:bg-slate-800 rounded-xl flex flex-col overflow-hidden border border-slate-300 dark:border-slate-700 relative transition-all duration-200" :style="isDesktop ? { width: desempenosCollapsed ? '88px' : col3Width + 'px' } : {}">
          <LectoSistemDesempenos
            :desempenos="desempenos" :selected-desempenos-count="selectedDesempenosCount"
            :loading-desempenos="loadingDesempenos" :selected-grado-id="selectedGradoId"
            v-model:active-capacidad-tab="activeCapacidadTab"
            :desempenos-por-capacidad="desempenosPorCapacidad"
            v-model:selected-desempeno-ids="selectedDesempenoIds"
            :loading="loading" :error="error" :is-breakdown-valid="isBreakdownValid"
            :fill-height="true"
            :collapsed="desempenosCollapsed"
            @select-all-capacidad="selectAllCapacidad"
            @deselect-all-capacidad="deselectAllCapacidad"
            @generar-preguntas="onGenerarPreguntas"
            @toggle-collapse="desempenosCollapsed = !desempenosCollapsed" />
        </aside>
        
      </div>

      <!-- ══════════════════════════════════════════
           HISTORIAL TAB
      ══════════════════════════════════════════ -->
      <div v-show="activeTab === 'historial'" class="flex-1 min-h-0 bg-white dark:bg-slate-800 rounded-xl border border-slate-300 dark:border-slate-700 overflow-hidden p-4 sm:p-6 flex flex-col">
        <div v-if="loadingHistory" class="flex-1 flex flex-col items-center justify-center">
          <Loader2 class="w-8 h-8 text-slate-800 dark:text-white animate-spin mb-4" />
          <p class="text-slate-500 dark:text-slate-400 text-sm">Cargando historial...</p>
        </div>
        <div v-else-if="fetchError" class="flex-1 flex flex-col items-center justify-center gap-3">
          <p class="text-red-400 text-sm text-center">{{ fetchError }}</p>
          <BaseButton variant="secondary" size="sm" @click="fetchHistory()">Reintentar</BaseButton>
        </div>
        <div v-else-if="history.length === 0" class="flex-1 flex flex-col items-center justify-center">
          <History class="w-10 h-10 text-slate-800 dark:text-white/20 mx-auto mb-4" />
          <h3 class="text-slate-800 dark:text-white font-medium mb-2">Sin exámenes guardados</h3>
          <p class="text-slate-500 dark:text-slate-400 text-sm max-w-md mx-auto text-center">Los exámenes que generes se guardarán automáticamente aquí.</p>
        </div>
        <div v-else class="flex-1 overflow-y-auto space-y-4">
          <div class="flex items-center gap-1.5">
            <h3 class="text-slate-800 dark:text-white font-medium flex items-center gap-2">Exámenes Generados ({{ history.length }})</h3>
            <div class="relative">
              <button @click.stop="openClearMenu = !openClearMenu" class="p-1.5 rounded-lg text-slate-500 dark:text-slate-400 hover:text-slate-800 dark:hover:text-white hover:bg-slate-200 dark:hover:bg-slate-700 transition-colors cursor-pointer" aria-label="Opciones del historial">
                <MoreVertical class="w-4 h-4" />
              </button>
              <div v-if="openClearMenu" class="absolute left-0 top-full mt-1 z-20 min-w-[10rem] overflow-hidden rounded-xl border border-slate-200 dark:border-slate-700 bg-white dark:bg-slate-800 shadow-lg">
                <button @click.stop="openClearMenu = false; confirmarLimpiarHistorial()" class="flex w-full items-center gap-2 px-3 py-2 text-left text-[11px] font-bold text-red-500 hover:bg-red-50 dark:hover:bg-red-900/20 transition-colors cursor-pointer">
                  <Trash2 class="w-3.5 h-3.5" />Limpiar todo
                </button>
              </div>
            </div>
          </div>
          <div class="grid grid-cols-1 sm:grid-cols-2 md:grid-cols-3 lg:grid-cols-4 gap-4">
            <div v-for="(entry, index) in history" :key="entry.id" class="bg-slate-50 dark:bg-slate-950 rounded-xl border border-slate-300 dark:border-slate-700 p-4 flex flex-col gap-3 hover:shadow-md hover:border-slate-400 dark:hover:border-slate-600 transition-all duration-200">
              <div>
                <h4 class="text-sm font-semibold text-slate-800 dark:text-white truncate">{{ entry.resultado.examen.titulo }}</h4>
                <div class="text-[11px] text-slate-500 mt-1">{{ formatFechaHora(entry.fechaCreacion) }}</div>
              </div>
              <div class="text-[11px] text-slate-500 dark:text-slate-400">
                <div>Grado: {{ entry.gradoLabel }}</div>
                <div>Preguntas: {{ entry.resultado.total_preguntas }}</div>
              </div>
              <div class="flex items-center justify-between gap-2 mt-auto">
                <div class="inline-flex items-stretch overflow-hidden rounded-lg border border-slate-300 dark:border-slate-700 bg-white dark:bg-slate-800 divide-x divide-slate-300 dark:divide-slate-700">
                  <button @click="cargarExamen(index)" class="flex items-center gap-1 px-2 py-1.5 text-[10px] font-bold whitespace-nowrap text-slate-600 dark:text-slate-300 hover:bg-slate-100 dark:hover:bg-slate-700 transition-colors cursor-pointer">
                    <Eye class="w-3.5 h-3.5" />Ver
                  </button>
                  <button @click="descargarWordHistorial(index)" class="flex items-center gap-1 px-2 py-1.5 text-[10px] font-bold whitespace-nowrap text-slate-600 dark:text-slate-300 hover:bg-slate-100 dark:hover:bg-slate-700 transition-colors cursor-pointer">
                    <FileTypeIcon extension="docx" size="xs" />Word
                  </button>
                  <button @click="abrirAsignar(entry)" class="flex items-center gap-1 px-2 py-1.5 text-[10px] font-bold whitespace-nowrap text-slate-600 dark:text-slate-300 hover:bg-slate-100 dark:hover:bg-slate-700 transition-colors cursor-pointer">
                    <Send class="w-3.5 h-3.5" />Asignar
                  </button>
                </div>
                <div class="relative shrink-0">
                  <button @click.stop="openMenuId = openMenuId === entry.id ? null : entry.id" class="p-1.5 rounded-lg text-slate-500 dark:text-slate-400 hover:text-slate-800 dark:hover:text-white hover:bg-slate-200 dark:hover:bg-slate-700 transition-colors cursor-pointer" aria-label="Más opciones">
                    <MoreVertical class="w-4 h-4" />
                  </button>
                  <div v-if="openMenuId === entry.id" class="absolute right-0 bottom-full mb-1 z-20 min-w-[9rem] overflow-hidden rounded-xl border border-slate-200 dark:border-slate-700 bg-white dark:bg-slate-800 shadow-lg">
                    <button @click.stop="confirmarEliminar(entry.id); openMenuId = null" class="flex w-full items-center gap-2 px-3 py-2 text-left text-[11px] font-bold text-red-500 hover:bg-red-50 dark:hover:bg-red-900/20 transition-colors cursor-pointer">
                      <Trash2 class="w-3.5 h-3.5" />Eliminar
                    </button>
                  </div>
                </div>
              </div>
            </div>
          </div>
        </div>
      </div>

      <!-- ══════════════════════════════════════════
           SISTEMATIZADOR TAB (comentado)
      ══════════════════════════════════════════ -->
      <!-- <div v-show="activeTab === 'sistematizador'" class="flex-1 min-h-0 bg-white dark:bg-slate-800 rounded-xl border border-slate-300 dark:border-slate-700 overflow-hidden">
        <Sistematizador />
      </div> -->

    </div>

    <!-- Modals go here (unchanged logic) -->
    <ExamPreviewModal :entry="previewEntry" :loading-delete="loadingDelete === previewEntry?.id" :is-loading="!!loadingPreview" :downloading-word="downloadingPreviewWord" @close="previewEntry = null" @eliminar="onPreviewEliminar" @descargar-word="descargarWordDesdePreview" />
    <FilePreviewModal :open="isPreviewOpen" :file="previewFile" :url="previewUrl" @close="closePreview" />
    <Teleport to="body">
      <Transition name="modal">
        <div v-if="showTextosModal" class="fixed inset-0 z-50 flex items-center justify-center p-4">
          <div class="absolute inset-0 bg-slate-50 dark:bg-slate-950/80 backdrop-blur-sm -z-10" @click="showTextosModal = false"></div>
          <div class="bg-white dark:bg-slate-800 rounded-2xl w-full max-w-4xl shadow-2xl border border-slate-300 dark:border-slate-600 flex flex-col max-h-full">
            <div class="flex items-center justify-between px-5 py-4 border-b border-slate-300 dark:border-slate-600">
              <h3 class="text-slate-800 dark:text-white font-medium flex items-center gap-2"><FileText class="w-5 h-5"/> Textos Base</h3>
              <button @click="showTextosModal = false" class="p-1.5 rounded-full hover:bg-slate-200 dark:bg-slate-200 dark:bg-slate-700/50 text-slate-500 dark:text-slate-400 hover:text-slate-800 dark:text-white"><X class="w-5 h-5" /></button>
            </div>
            <div class="flex-1 overflow-y-auto p-5">
              <div class="space-y-4">
                <div v-for="(texto, idx) in textosBase" :key="idx" class="bg-slate-50 dark:bg-slate-950 rounded-xl p-4 border border-slate-300 dark:border-slate-700">
                  <div class="flex flex-wrap justify-between items-center gap-2 mb-3">
                    <h4 class="text-sm font-medium text-slate-800 dark:text-white">Texto {{ idx + 1 }}</h4>
                    <div class="flex flex-wrap items-center gap-2">
                      <input type="file" :id="'file-' + idx" class="hidden" :disabled="texto.uploadingFile" accept=".pdf,.doc,.docx" multiple @change="(e) => handleFileUploadAt(idx, e)" />
                      <label :for="'file-' + idx" class="cursor-pointer text-xs flex items-center gap-1.5 px-3 py-1.5 bg-slate-200 dark:bg-slate-200 dark:bg-slate-700/50 hover:bg-slate-200 dark:hover:bg-slate-600 text-slate-800 dark:text-white rounded-lg transition-colors" :class="{ 'opacity-50 pointer-events-none': texto.uploadingFile }"><CloudUpload class="w-3.5 h-3.5" /> Archivo</label>
                      <BaseButton v-if="texto.filesMetadata?.archivos?.length" variant="destructive" size="sm" class="ml-2" @click="clearFilesAt(idx)">Eliminar archivo</BaseButton>
                      <button v-if="textosBase.length > 1" @click="removeTexto(idx)" class="text-slate-500 dark:text-slate-400 hover:text-red-400 ml-2"><Trash2 class="w-4 h-4" /></button>
                    </div>
                  </div>
                  <UploadStatus
                    class="mb-3"
                    :uploading="texto.uploadingFile"
                    :error="texto.uploadError"
                    :metadata="texto.filesMetadata"
                    :has-text="!!texto.texto.trim()"
                    :preview-files="getSourceFiles(texto.id)"
                    accent="teal"
                    @preview="(fi) => openTextoPreview(idx, fi)"
                  />
                  <div class="grid grid-cols-1 sm:grid-cols-2 gap-2 mb-3">
                    <div class="space-y-1">
                      <label :for="'autor-' + idx" class="flex items-center gap-1.5 text-[10px] font-semibold uppercase tracking-wider text-slate-500 dark:text-slate-400">
                        <UserRound class="w-3 h-3" /> Autor
                      </label>
                      <input
                        :id="'autor-' + idx"
                        v-model="texto.autor"
                        type="text"
                        maxlength="200"
                        placeholder="Opcional: la IA lo detectará"
                        class="w-full bg-slate-50 dark:bg-slate-700 border border-slate-300 dark:border-slate-600 rounded-xl py-2 px-3 text-xs font-bold text-slate-700 dark:text-slate-200 placeholder:font-normal placeholder:text-slate-400 dark:placeholder:text-slate-500 outline-none focus:ring-2 focus:ring-teal-500/50 focus:border-teal-500 transition-all"
                      />
                    </div>
                    <div class="space-y-1">
                      <label :for="'fuente-' + idx" class="flex items-center gap-1.5 text-[10px] font-semibold uppercase tracking-wider text-slate-500 dark:text-slate-400">
                        <Link2 class="w-3 h-3" /> Fuente
                      </label>
                      <input
                        :id="'fuente-' + idx"
                        v-model="texto.fuente"
                        type="text"
                        maxlength="300"
                        placeholder="Opcional: la IA lo detectará"
                        class="w-full bg-slate-50 dark:bg-slate-700 border border-slate-300 dark:border-slate-600 rounded-xl py-2 px-3 text-xs font-bold text-slate-700 dark:text-slate-200 placeholder:font-normal placeholder:text-slate-400 dark:placeholder:text-slate-500 outline-none focus:ring-2 focus:ring-teal-500/50 focus:border-teal-500 transition-all"
                      />
                    </div>
                  </div>
                  <textarea v-model="texto.texto" class="w-full h-32 bg-slate-50 dark:bg-slate-700 border border-slate-300 dark:border-slate-600 rounded-xl p-3 text-sm font-bold text-slate-700 dark:text-slate-200 outline-none focus:ring-2 focus:ring-teal-500/50 focus:border-teal-500 transition-all resize-none placeholder-slate-400" placeholder="Escribe o pega el texto base aquí..."></textarea>
                </div>
                <BaseButton v-if="textosBase.length < 4" variant="secondary" block @click="addTexto">
                  <template #icon><Plus class="w-4 h-4" /></template>Agregar otro texto
                </BaseButton>
              </div>
            </div>
            <div class="p-5 border-t border-slate-300 dark:border-slate-600 text-right"><BaseButton variant="primary" size="sm" @click="showTextosModal = false">Aceptar</BaseButton></div>
          </div>
        </div>
      </Transition>
    </Teleport>
    <Teleport to="body">
      <Transition name="modal">
        <div v-if="asignarModal" class="fixed inset-0 z-50 flex items-center justify-center p-4">
          <div class="absolute inset-0 bg-slate-50 dark:bg-slate-950/80 backdrop-blur-sm -z-10" @click="asignarModal = null"></div>
          <div class="bg-white dark:bg-slate-800 rounded-2xl w-full max-w-md shadow-2xl border border-slate-300 dark:border-slate-600 flex flex-col">
            <div class="px-5 py-4 border-b border-slate-300 dark:border-slate-600 flex items-center justify-between"><h3 class="text-slate-800 dark:text-white font-medium text-lg">Asignar Examen</h3><button @click="asignarModal = null" class="text-slate-500 dark:text-slate-400 hover:text-slate-800 dark:text-white"><X class="w-5 h-5"/></button></div>
            <div class="p-5 space-y-4">
              <!-- Selector de Aula -->
              <div>
                <label class="block text-xs font-bold text-slate-600 dark:text-slate-300 mb-1.5">
                  Sección <span class="font-normal text-slate-400">(de mis aulas)</span>
                </label>
                <div v-if="loadingAulas" class="flex justify-center py-4">
                  <Loader2 class="w-5 h-5 animate-spin text-teal-400" />
                </div>
                <div v-else-if="codigosClaseLecto.length === 0" class="text-xs text-slate-400 dark:text-slate-500 bg-slate-50 dark:bg-slate-800 rounded-xl px-4 py-3 border border-slate-300 dark:border-slate-700">
                  No tienes aulas activas. Crea una primero en la sección Aulas.
                </div>
                <template v-else>
                  <select v-model="codigoClaseIdLecto" class="w-full bg-slate-50 dark:bg-slate-950 border border-slate-300 dark:border-slate-600 rounded-xl py-2.5 px-3.5 text-sm text-slate-700 dark:text-slate-200 outline-none focus:ring-2 focus:ring-teal-500/50 focus:border-teal-500 transition-all">
                    <option :value="null">— Selecciona un aula —</option>
                    <option v-for="c in codigosClaseLecto" :key="c.id" :value="c.id">
                      {{ c.grado_nombre }} — Sección {{ c.seccion }}{{ c.total_estudiantes ? ` (${c.total_estudiantes} est.)` : '' }}
                    </option>
                  </select>
                  <p v-if="codigoClaseSeleccionadoLecto" class="mt-1.5 text-[11px] text-slate-400 dark:text-slate-500 flex items-center gap-1">
                    Código: <span class="font-mono font-bold">{{ codigoClaseSeleccionadoLecto.codigo }}</span>
                    · {{ codigoClaseSeleccionadoLecto.total_estudiantes }} estudiante(s) registrado(s)
                  </p>
                </template>
              </div>
              <div><label class="block text-xs font-bold text-slate-600 dark:text-slate-300 mb-1.5 uppercase tracking-widest">Fecha Programada</label><input v-model="asignarForm.fecha" type="date" class="w-full bg-slate-50 dark:bg-slate-700 border border-slate-300 dark:border-slate-600 rounded-xl py-2.5 px-3.5 text-sm font-bold text-slate-700 dark:text-slate-200 outline-none focus:ring-2 focus:ring-teal-500/50 focus:border-teal-500 transition-all"></div>
              <div class="grid grid-cols-2 gap-3">
                <div><label class="block text-xs font-bold text-slate-600 dark:text-slate-300 mb-1.5 uppercase tracking-widest">Hora Inicio</label><input v-model="asignarForm.hora_inicio" type="time" class="w-full bg-slate-50 dark:bg-slate-700 border border-slate-300 dark:border-slate-600 rounded-xl py-2.5 px-3.5 text-sm font-bold text-slate-700 dark:text-slate-200 outline-none focus:ring-2 focus:ring-teal-500/50 focus:border-teal-500 transition-all"></div>
                <div><label class="block text-xs font-bold text-slate-600 dark:text-slate-300 mb-1.5 uppercase tracking-widest">Hora Fin</label><input v-model="asignarForm.hora_fin" type="time" class="w-full bg-slate-50 dark:bg-slate-700 border border-slate-300 dark:border-slate-600 rounded-xl py-2.5 px-3.5 text-sm font-bold text-slate-700 dark:text-slate-200 outline-none focus:ring-2 focus:ring-teal-500/50 focus:border-teal-500 transition-all"></div>
              </div>
              <div class="pt-2 space-y-3">
                <Checkbox v-model="asignarForm.mezclar_preguntas"><span class="text-sm text-slate-600 dark:text-slate-300">Mezclar orden de preguntas</span></Checkbox>
                <Checkbox v-model="asignarForm.mezclar_alternativas"><span class="text-sm text-slate-600 dark:text-slate-300">Mezclar alternativas</span></Checkbox>
              </div>
            </div>
            <div class="p-5 border-t border-slate-300 dark:border-slate-600 flex justify-end gap-3">
              <BaseButton variant="secondary" size="sm" @click="asignarModal = null">Cancelar</BaseButton>
              <BaseButton variant="primary" size="sm" :disabled="!codigoClaseIdLecto" :loading="loadingAsignar" @click="confirmarAsignar">
                <template #icon><Send class="w-3.5 h-3.5" /></template>Asignar
              </BaseButton>
            </div>
          </div>
        </div>
      </Transition>
    </Teleport>

    <!-- Modal: chat para describir el tema de la lectura -->
    <Teleport to="body">
      <Transition name="modal">
        <div v-if="showTemaModal" class="fixed inset-0 z-[100] flex items-end sm:items-center justify-center p-0 sm:p-4" @click.self="showTemaModal = false">
          <div class="absolute inset-0 bg-slate-950/60 backdrop-blur-sm" @click="showTemaModal = false"></div>

          <div class="relative w-full sm:max-w-5xl xl:max-w-6xl bg-white dark:bg-slate-800 rounded-t-2xl sm:rounded-2xl shadow-2xl border-0 sm:border border-slate-300 dark:border-slate-700 flex flex-col max-h-[92dvh] sm:max-h-[90vh]">
            <!-- Header -->
            <div class="flex items-center justify-between gap-3 px-5 py-4 border-b border-slate-200 dark:border-slate-700 shrink-0">
              <div class="flex items-center gap-2.5 min-w-0">
                <div class="w-9 h-9 rounded-full bg-gradient-to-br from-teal-400 to-emerald-500 text-white flex items-center justify-center shrink-0">
                  <Sparkles class="w-4 h-4" />
                </div>
                <div class="min-w-0">
                  <h3 class="text-sm sm:text-base font-bold text-slate-800 dark:text-white">Tema de la lectura</h3>
                  <p class="text-[11px] text-slate-500 dark:text-slate-400">Elige el tema y los desempeños que evaluarás.</p>
                </div>
              </div>
              <button @click="showTemaModal = false" class="p-1.5 rounded-lg hover:bg-slate-100 dark:hover:bg-slate-700 text-slate-400 hover:text-slate-600 dark:hover:text-slate-200 transition-colors cursor-pointer" title="Cerrar">
                <X class="w-4 h-4" />
              </button>
            </div>

            <!-- Body: tema (izquierda) + desempeños (derecha) -->
            <div class="flex-1 min-h-0 overflow-y-auto lg:overflow-hidden grid grid-cols-1 lg:grid-cols-[minmax(0,1fr)_minmax(0,1fr)] lg:grid-rows-1">
              <!-- Columna del tema -->
              <div class="p-4 sm:p-5 space-y-3.5 lg:overflow-y-auto custom-scrollbar">
                <!-- Burbuja del asistente -->
                <div class="flex items-start gap-2.5">
                  <div class="w-8 h-8 rounded-full bg-gradient-to-br from-teal-400 to-emerald-500 text-white flex items-center justify-center shrink-0 shadow-sm">
                    <Sparkles class="w-4 h-4" />
                  </div>
                  <div class="flex-1 min-w-0 rounded-2xl rounded-tl-md border border-teal-200/80 dark:border-teal-800/50 bg-teal-50/70 dark:bg-teal-950/30 px-3.5 py-2.5">
                    <p class="text-xs text-teal-800 dark:text-teal-300 leading-relaxed font-medium">
                      Describe el tema de la lectura. Puedes mencionar el lugar, los personajes o el enfoque que quieres.
                    </p>
                  </div>
                </div>

                <!-- Compositor -->
                <div class="rounded-2xl border border-slate-300 dark:border-slate-700 bg-white dark:bg-slate-900 p-3 shadow-sm transition-all focus-within:ring-2 focus-within:ring-teal-500/40 focus-within:border-teal-500">
                  <label for="lecto-tema-modal" class="flex items-center gap-1.5 px-0.5 mb-1.5 text-[10px] font-semibold uppercase tracking-wider text-slate-500 dark:text-slate-400">
                    <Lightbulb class="w-3 h-3" /> Tema de la lectura
                  </label>
                  <textarea
                    ref="temaTextareaRef"
                    id="lecto-tema-modal"
                    v-model="temaLectura"
                    rows="9"
                    maxlength="300"
                    placeholder="Ej.: Una historia sobre el cuidado del agua en Huánuco, con personajes escolares..."
                    class="w-full min-h-[220px] max-h-[45vh] resize-none bg-transparent border-0 outline-none text-sm sm:text-base font-semibold text-slate-700 dark:text-slate-200 placeholder:font-normal placeholder:text-slate-400 dark:placeholder:text-slate-500 leading-relaxed custom-scrollbar"
                    @input="resizeTemaTextarea"
                    @keydown.enter.exact.prevent="enviarTemaDesdeModal"
                  ></textarea>

                  <div class="flex items-center justify-between gap-2 pt-2.5 border-t border-slate-200 dark:border-slate-700">
                    <div class="flex flex-wrap items-center gap-2 min-w-0">
                      <span class="inline-flex items-center gap-1 rounded-full border border-teal-200 dark:border-teal-800/60 bg-teal-50 dark:bg-teal-900/30 px-2 py-0.5 text-[9px] font-bold text-teal-600 dark:text-teal-400">
                        <Sparkles class="w-3 h-3 shrink-0" /> Generado por el sistema
                      </span>
                      <span class="text-[9px] text-slate-400 dark:text-slate-500">
                        {{ temaLectura.length }}/300
                      </span>
                    </div>
                    <div class="w-10 h-10 shrink-0">
                      <Transition name="send-pop">
                        <button
                          v-if="temaLectura.trim() || loading"
                          type="button"
                          @click="enviarTemaDesdeModal"
                          :disabled="loading"
                          class="w-10 h-10 shrink-0 rounded-full flex items-center justify-center bg-gradient-to-br from-teal-400 to-emerald-500 text-white shadow-sm hover:brightness-110 active:scale-95 disabled:opacity-50 disabled:cursor-not-allowed transition-all cursor-pointer"
                          title="Generar examen con este tema"
                          aria-label="Generar examen con este tema"
                        >
                          <Loader2 v-if="loading" class="w-4 h-4 animate-spin" />
                          <ArrowUp v-else class="w-5 h-5 stroke-[2.5]" />
                        </button>
                      </Transition>
                    </div>
                  </div>
                </div>

                <p v-if="error" class="flex items-start gap-1.5 text-[11px] text-red-500 dark:text-red-400 leading-relaxed">
                  <AlertTriangle class="w-3.5 h-3.5 shrink-0 mt-0.5" /> {{ error }}
                </p>

                <p class="text-[10px] text-slate-400 dark:text-slate-500 text-center">
                  Enter para generar · Shift+Enter para nueva línea
                </p>
              </div>

              <!-- Columna de desempeños -->
              <div class="min-h-0 flex flex-col border-t lg:border-t-0 lg:border-l border-slate-200 dark:border-slate-700 h-[55dvh] lg:h-full lg:min-h-0 overflow-hidden bg-slate-50/40 dark:bg-slate-950/20">
                <!-- Selector de grado / público objetivo -->
                <div class="px-3 pt-3 pb-3 border-b border-slate-200 dark:border-slate-700 shrink-0 bg-white dark:bg-slate-800">
                  <label class="flex items-center gap-1.5 mb-1.5 text-[10px] font-semibold uppercase tracking-wider text-slate-500 dark:text-slate-400">
                    <GraduationCap class="w-3.5 h-3.5" /> Grado / Público objetivo
                  </label>
                  <div v-if="loadingGrados" class="h-11 bg-slate-100 dark:bg-slate-800 rounded-xl animate-pulse"></div>
                  <ComboBox v-else v-model="selectedGradoId" :options="gradoOptions" placeholder="Seleccionar grado..." />
                </div>

                <div class="flex-1 min-h-0 overflow-hidden">
                  <LectoSistemDesempenos
                    :desempenos="desempenos"
                    :selected-desempenos-count="selectedDesempenosCount"
                    :loading-desempenos="loadingDesempenos"
                    :selected-grado-id="selectedGradoId"
                    v-model:active-capacidad-tab="activeCapacidadTab"
                    :desempenos-por-capacidad="desempenosPorCapacidad"
                    v-model:selected-desempeno-ids="selectedDesempenoIds"
                    :loading="loading"
                    :error="error"
                    :is-breakdown-valid="isBreakdownValid"
                    :fill-height="true"
                    embedded
                    @select-all-capacidad="selectAllCapacidad"
                    @deselect-all-capacidad="deselectAllCapacidad"
                  />
                </div>
              </div>
            </div>
          </div>
        </div>
      </Transition>
    </Teleport>
  </div>
</template>

<style scoped>
@keyframes robot-float-lecto {
  0%, 100% {
    transform: translateY(0) rotate(0deg) scale(1);
  }
  25% {
    transform: translateY(-2px) rotate(-8deg) scale(1.1);
  }
  75% {
    transform: translateY(-2px) rotate(8deg) scale(1.1);
  }
}

.animate-robot-lecto {
  animation: robot-float-lecto 4s ease-in-out infinite;
  transform-origin: center bottom;
}

/* Aparición del botón de enviar del compositor de tema */
.send-pop-enter-active {
  animation: send-pop-in 240ms cubic-bezier(0.34, 1.56, 0.64, 1);
}

.send-pop-leave-active {
  animation: send-pop-out 140ms ease-in forwards;
}

@keyframes send-pop-in {
  0% {
    opacity: 0;
    transform: scale(0.4) translateY(8px);
  }
  70% {
    opacity: 1;
    transform: scale(1.08) translateY(0);
  }
  100% {
    opacity: 1;
    transform: scale(1) translateY(0);
  }
}

@keyframes send-pop-out {
  0% {
    opacity: 1;
    transform: scale(1);
  }
  100% {
    opacity: 0;
    transform: scale(0.5) translateY(4px);
  }
}
</style>
