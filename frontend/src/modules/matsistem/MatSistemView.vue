<script setup lang="ts">
import { shallowRef, ref, computed, onMounted, onUnmounted, watch } from 'vue';

// import Sistematizador from '../generador/components/Sistematizador.vue';
import { useMatSistemHistory } from './composables/useMatSistemHistory';
import { useMatSistem } from './composables/useMatSistem';
import { showDeleteConfirm, Toast } from '../../shared/utils/swal';
import { desempenosService, asignacionesService, codigosClaseService } from '../../shared/services/api';
import { construirFechaISO, formatFechaHora } from '../../shared/utils/dateUtils';
import type { AsignacionPayload, CodigoClase } from '../../shared/services/api';
import {
  Brain, Sparkles, LayoutGrid, History, Trash2,
  GraduationCap, Loader2, X,
  CloudUpload, Target, Calculator, RefreshCw, Shapes, BarChart3, BookOpen, Hash,
  Eye, Send, PanelLeft, MoreVertical,
} from 'lucide-vue-next';

import Checkbox from '../../shared/components/Checkbox.vue';
import ComboBox from '../../shared/components/ComboBox.vue';
import BaseButton from '../../shared/components/BaseButton.vue';
import FileTypeIcon from '../../shared/components/FileTypeIcon.vue';
import UploadStatus from '../../shared/components/UploadStatus.vue';
import FilePreviewModal from '../../shared/components/FilePreviewModal.vue';
import { useFilePreview } from '../../shared/composables/useFilePreview';
import MatSistemDesempenos from './components/MatSistemDesempenos.vue';
import MatSistemResults from './components/MatSistemResults.vue';
import MatSistemExamPreviewModal from './components/MatSistemExamPreviewModal.vue';
import Navbar from '../../shared/components/Navbar.vue';
import type { ExamenHistoryEntry } from '../../shared/types';
import type { GradoMatematica } from '../../shared/types/matematica';

const {
  grados,
  desempenos,
  selectedGradoId,
  selectedCompetenciaId,
  selectedDesempenoIds,
  selectedNivelDificultad,
  nivelesDificultad,
  competencias,
  cantidadPreguntas,
  useTextoBase,
  contenidoTematico,
  tipoProducto,
  selectedFiles,
  filesMetadata,
  uploadingFile,
  uploadError,
  loading,
  loadingDesempenos,
  loadingGrados,
  descargandoWord,
  error,
  resultado,
  showResults,
  activeCapacidadTab,
  activeTab,
  desempenosPorCapacidad,
  selectedDesempenosCount,
  gradoOptions,
  capacidadesActuales,
  loadInitialData,
  selectAllCapacidad,
  deselectAllCapacidad,
  deselectAll,
  handleFileUpload,
  clearFiles,
  generarPreguntas,
  descargarExamenWord
} = useMatSistem();

const { previewFile, previewUrl, isPreviewOpen, openPreview, closePreview } = useFilePreview();

function openUploadedPreview(fileIdx: number) {
  const file = selectedFiles.value[fileIdx];
  if (file) openPreview(file);
}

const {
  history,
  loadingHistory,
  fetchError,
  fetchHistory,
  saveExam,
  getFullExam,
  removeExam,
  loadingDelete,
} = useMatSistemHistory();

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
const loadingPreview = shallowRef<string | null>(null);
// const loadingLink = shallowRef<string | null>(null);
const loadingWordDownload = shallowRef<string | null>(null);
const downloadingPreviewWord = ref(false);

// Asignar examen modal
const asignarModal = ref<{ examenId: number } | null>(null);
const codigosClaseMat = ref<CodigoClase[]>([]);
const loadingAulas = ref(false);
const codigoClaseIdMat = ref<number | null>(null);
const codigoClaseSeleccionadoMat = computed(() =>
  codigosClaseMat.value.find(c => c.id === codigoClaseIdMat.value) ?? null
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
  codigoClaseIdMat.value = null;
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
    codigosClaseMat.value = (await codigosClaseService.getAll()).filter(a => a.is_active);
  } catch {
    codigosClaseMat.value = [];
  } finally {
    loadingAulas.value = false;
  }
}

async function confirmarAsignar() {
  if (!asignarModal.value) return;
  if (!codigoClaseIdMat.value) {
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
      tipo_examen: 'matematica',
      examen_id: asignarModal.value.examenId,
      codigo_clase_id: codigoClaseIdMat.value,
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
    const grado = (grados.value as GradoMatematica[]).find((g: GradoMatematica) => g.id === selectedGradoId.value);
    await saveExam(newVal, grado ? `Grado ${grado.numero} - ${grado.nivel}` : newVal.grado, {
      grado_id: selectedGradoId.value,
      competencia_id: selectedCompetenciaId.value,
      nivel_dificultad: selectedNivelDificultad.value,
      modelo: 'gemini',
      tipo_producto: tipoProducto.value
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

async function onGenerarPreguntas() {
  if (!isDesktop.value) {
    mobileTab.value = 'results';
  }
  await generarPreguntas();
}

async function confirmarLimpiarHistorial() {
  const confirmed = await showDeleteConfirm('¿Limpiar todo el historial?', 'Se eliminarán todos los exámenes guardados');
  if (!confirmed) return;
  const ids = history.value.map(e => e.id);
  await Promise.allSettled(ids.map(id => removeExam(id)));
  await fetchHistory();
  Toast.fire({ icon: 'success', title: 'Historial limpiado' });
}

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

// Icons and Visuals for Competencias
const COMP_ICONS: Record<number, typeof Calculator> = {
    1: Calculator,
    2: RefreshCw,
    3: Shapes,
    4: BarChart3
};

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
    
    <!-- Header unificado -->
    <Navbar title="MatSistem" subtitle="Matemática práctica con IA" :show-home="true">
      <template #center>
        <div class="flex items-center bg-white dark:bg-slate-800 rounded-full p-1 border border-slate-300 dark:border-slate-700 shadow-sm overflow-x-auto flex-nowrap [scrollbar-width:none] [&::-webkit-scrollbar]:hidden">
          <button @click="activeTab = 'generador'" class="shrink-0 px-3 sm:px-4 py-1.5 rounded-full text-xs font-medium transition-all cursor-pointer" :class="activeTab === 'generador' ? 'bg-indigo-500 text-white shadow' : 'text-slate-500 dark:text-slate-400 hover:text-slate-800 dark:hover:text-white'">Generador</button>
          <button @click="activeTab = 'historial'" class="shrink-0 px-3 sm:px-4 py-1.5 rounded-full text-xs font-medium transition-all flex items-center gap-1.5 cursor-pointer" :class="activeTab === 'historial' ? 'bg-indigo-500 text-white shadow' : 'text-slate-500 dark:text-slate-400 hover:text-slate-800 dark:hover:text-white'">Historial <span v-if="history.length" class="text-[10px] bg-slate-200 dark:bg-slate-700 text-slate-800 dark:text-white px-1.5 rounded-full">{{ history.length }}</span></button>
          <!-- <button @click="activeTab = 'sistematizador'" class="shrink-0 px-3 sm:px-4 py-1.5 rounded-full text-xs font-medium transition-all" :class="activeTab === 'sistematizador' ? 'bg-indigo-500 text-white shadow' : 'text-slate-500 dark:text-slate-400 hover:text-slate-800 dark:hover:text-white'">Sistematizador</button> -->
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
            <template v-if="selectedCompetenciaId">
              <div class="flex flex-col items-center gap-1 w-full px-2">
                <Brain class="w-3.5 h-3.5 text-slate-400 shrink-0" />
                <span class="text-[9px] font-bold text-indigo-500 text-center">
                  C{{ competencias.find((c: any) => c.id === selectedCompetenciaId)?.codigo ?? '' }}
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
            <template v-if="selectedDesempenosCount > 0">
              <div class="w-8 h-px bg-slate-200 dark:bg-slate-700 shrink-0" />
              <div class="flex flex-col items-center gap-1 shrink-0">
                <Hash class="w-3.5 h-3.5 text-slate-400" />
                <span class="text-[11px] font-bold text-indigo-500">{{ selectedDesempenosCount }}</span>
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
                  :class="selectedNivelDificultad === nivel.id ? 'bg-indigo-500 dark:bg-indigo-600 text-white shadow-sm dark:shadow-none' : 'text-slate-500 dark:text-slate-400 hover:text-slate-700 dark:text-slate-200'">
                  {{ nivel.nombre }}
                </button>
              </div>
            </div>

            <div class="space-y-3">
              <label class="text-[11px] font-semibold text-slate-500 dark:text-slate-400 uppercase tracking-wider flex items-center gap-2"><Target class="w-3.5 h-3.5"/> Competencia</label>
              <div class="grid grid-cols-1 gap-2">
                <button
                    v-for="comp in competencias"
                    :key="comp.id"
                    @click="selectedCompetenciaId = comp.id"
                    class="p-2.5 rounded-xl border transition-all text-left flex items-center gap-2.5 cursor-pointer"
                    :class="selectedCompetenciaId === comp.id ? 'border-indigo-500 bg-indigo-50 dark:bg-indigo-500/10' : 'border-slate-300 dark:border-slate-700 bg-slate-50 dark:bg-slate-950 hover:border-slate-300'">
                    <component :is="COMP_ICONS[comp.codigo]" class="w-4 h-4 shrink-0" :class="selectedCompetenciaId === comp.id ? 'text-indigo-600 dark:text-indigo-400' : 'text-slate-500'" />
                    <span class="text-[10px] font-bold shrink-0" :class="selectedCompetenciaId === comp.id ? 'text-indigo-700 dark:text-indigo-300' : 'text-slate-600 dark:text-slate-400'">C{{ comp.codigo }}</span>
                    <span class="text-xs font-medium leading-snug" :class="selectedCompetenciaId === comp.id ? 'text-indigo-800 dark:text-indigo-200' : 'text-slate-500 dark:text-slate-400'">{{ comp.nombre }}</span>
                </button>
              </div>
            </div>

            <div class="space-y-3">
              <label class="text-[11px] font-semibold text-slate-500 dark:text-slate-400 uppercase tracking-wider flex items-center gap-2"><BookOpen class="w-3.5 h-3.5"/> Contexto / Problema</label>
              <input type="text" v-model="contenidoTematico" placeholder="Ej: fracciones, geometría..." class="w-full bg-slate-50 dark:bg-slate-700 border border-slate-300 dark:border-slate-600 rounded-xl py-2.5 px-3.5 text-xs font-bold text-slate-700 dark:text-slate-200 outline-none focus:ring-2 focus:ring-indigo-500/50 focus:border-indigo-500 transition-all placeholder-slate-400" />
              
              <div class="pt-2">
                <Checkbox v-model="useTextoBase" class="flex items-center gap-2 text-slate-600 dark:text-slate-300 mb-2">
                  <span class="text-xs font-medium">Usar Problema Base (Archivo)</span>
                </Checkbox>
                
                <div v-if="useTextoBase" class="space-y-2">
                    <div v-if="selectedFiles.length === 0 && !uploadingFile" class="relative">
                        <input type="file" accept=".pdf,.docx,.doc" multiple
                            @change="(e) => handleFileUpload(e)"
                            class="absolute inset-0 w-full h-full opacity-0 cursor-pointer z-10" />
                        <div class="flex items-center justify-center py-2 px-3 bg-slate-50 dark:bg-slate-950 border border-dashed border-slate-300 dark:border-slate-600 rounded-xl hover:border-indigo-400 transition-all duration-300">
                            <span class="text-slate-500 dark:text-slate-400 text-xs font-medium flex items-center gap-1.5"><CloudUpload class="w-4 h-4"/> PDF o Word</span>
                        </div>
                    </div>

                    <UploadStatus
                      :uploading="uploadingFile"
                      :error="uploadError"
                      :metadata="filesMetadata"
                      :has-text="true"
                      :preview-files="selectedFiles"
                      accent="indigo"
                      compact
                      @preview="openUploadedPreview"
                    />

                    <BaseButton v-if="selectedFiles.length > 0 && !uploadingFile && filesMetadata" variant="destructive" size="sm" @click="clearFiles">
                        <template #icon><X class="w-3.5 h-3.5" /></template>Quitar archivos
                    </BaseButton>
                </div>
              </div>
            </div>

            <div class="space-y-4">
              <label class="text-[11px] font-semibold text-slate-500 dark:text-slate-400 uppercase tracking-wider flex items-center gap-2"><Hash class="w-3.5 h-3.5"/> Cantidad de Preguntas</label>
              
              <div class="flex items-center gap-3 bg-slate-50 dark:bg-slate-950 p-3 rounded-xl border border-slate-300 dark:border-slate-700">
                <input type="range" v-model.number="cantidadPreguntas" min="1" max="20" class="flex-1 h-1 bg-slate-200 dark:bg-slate-700 rounded-full appearance-none accent-indigo-500" />
                <span class="w-6 text-center text-sm font-bold text-slate-800 dark:text-white">{{ cantidadPreguntas }}</span>
              </div>
            </div>

          </div>
        </aside>

        <!-- Splitter 1 -->
        <div v-if="!configCollapsed" class="hidden lg:flex w-2 cursor-col-resize shrink-0 hover:bg-slate-100 dark:bg-slate-800/50 items-center justify-center rounded transition-colors group" @mousedown.prevent="onMouseDownCol1">
          <div class="w-1 h-6 bg-white/20 rounded-full group-hover:bg-indigo-500/50 transition-colors"></div>
        </div>

        <!-- COLUMN 2: Resultados -->
        <main v-show="isDesktop || mobileTab === 'results'" class="flex-1 min-w-0 bg-white dark:bg-slate-800 rounded-xl border border-slate-300 dark:border-slate-700 flex flex-col overflow-hidden relative">
          <MatSistemResults :resultado="resultado" :loading="loading" :show-results="showResults" :descargando-word="descargandoWord" :fill-height="true" @descargar-examen-word="descargarExamenWord" />
        </main>

        <!-- Splitter 2 -->
        <div v-if="!desempenosCollapsed" class="hidden lg:flex w-2 cursor-col-resize shrink-0 hover:bg-slate-100 dark:bg-slate-800/50 items-center justify-center rounded transition-colors group" @mousedown.prevent="onMouseDownCol3">
          <div class="w-1 h-6 bg-white/20 rounded-full group-hover:bg-indigo-500/50 transition-colors"></div>
        </div>

        <!-- COLUMN 3: Desempeños -->
        <aside v-show="isDesktop || mobileTab === 'desempenos'" class="flex-1 lg:flex-none shrink-0 bg-white dark:bg-slate-800 rounded-xl flex flex-col overflow-hidden border border-slate-300 dark:border-slate-700 relative transition-all duration-200" :style="isDesktop ? { width: desempenosCollapsed ? '88px' : col3Width + 'px' } : {}">
          <MatSistemDesempenos
            :desempenos="desempenos" :selected-desempenos-count="selectedDesempenosCount"
            :loading-desempenos="loadingDesempenos" :selected-grado-id="selectedGradoId"
            v-model:active-capacidad-tab="activeCapacidadTab"
            :desempenos-por-capacidad="desempenosPorCapacidad"
            v-model:selected-desempeno-ids="selectedDesempenoIds"
            :loading="loading" :error="error" :capacidades-actuales="capacidadesActuales"
            :fill-height="true"
            :collapsed="desempenosCollapsed"
            @select-all-capacidad="selectAllCapacidad"
            @deselect-all-capacidad="deselectAllCapacidad"
            @deselect-all="deselectAll"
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
           SISTEMATIZADOR TAB
      ══════════════════════════════════════════ -->
      <!-- <div v-show="activeTab === 'sistematizador'" class="flex-1 min-h-0 bg-white dark:bg-slate-800 rounded-xl border border-slate-300 dark:border-slate-700 overflow-hidden">
        <Sistematizador />
      </div> -->

    </div>

    <!-- Modals go here -->
    <MatSistemExamPreviewModal :entry="previewEntry" :loading-delete="loadingDelete === previewEntry?.id" :is-loading="!!loadingPreview" :downloading-word="downloadingPreviewWord" @close="previewEntry = null" @eliminar="onPreviewEliminar" @descargar-word="descargarWordDesdePreview" />
    <FilePreviewModal :open="isPreviewOpen" :file="previewFile" :url="previewUrl" @close="closePreview" />
    
    <!-- Asignar Examen Modal -->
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
                  <Loader2 class="w-5 h-5 animate-spin text-indigo-400" />
                </div>
                <div v-else-if="codigosClaseMat.length === 0" class="text-xs text-slate-400 dark:text-slate-500 bg-slate-50 dark:bg-slate-800 rounded-xl px-4 py-3 border border-slate-300 dark:border-slate-700">
                  No tienes aulas activas. Crea una primero en la sección Aulas.
                </div>
                <template v-else>
                  <select v-model="codigoClaseIdMat" class="w-full bg-slate-50 dark:bg-slate-700 border border-slate-300 dark:border-slate-600 rounded-xl py-2.5 px-3.5 text-sm font-bold text-slate-700 dark:text-slate-200 outline-none focus:ring-2 focus:ring-indigo-500/50 focus:border-indigo-500 transition-all appearance-none cursor-pointer">
                    <option :value="null">— Selecciona un aula —</option>
                    <option v-for="c in codigosClaseMat" :key="c.id" :value="c.id">
                      {{ c.grado_nombre }} — Sección {{ c.seccion }}{{ c.total_estudiantes ? ` (${c.total_estudiantes} est.)` : '' }}
                    </option>
                  </select>
                  <p v-if="codigoClaseSeleccionadoMat" class="mt-1.5 text-[11px] text-slate-400 dark:text-slate-500 flex items-center gap-1">
                    Código: <span class="font-mono font-bold">{{ codigoClaseSeleccionadoMat.codigo }}</span>
                    · {{ codigoClaseSeleccionadoMat.total_estudiantes }} estudiante(s) registrado(s)
                  </p>
                </template>
              </div>
              <div><label class="block text-xs font-bold text-slate-600 dark:text-slate-300 mb-1.5 uppercase tracking-widest">Fecha Programada</label><input v-model="asignarForm.fecha" type="date" class="w-full bg-slate-50 dark:bg-slate-700 border border-slate-300 dark:border-slate-600 rounded-xl py-2.5 px-3.5 text-sm font-bold text-slate-700 dark:text-slate-200 outline-none focus:ring-2 focus:ring-indigo-500/50 focus:border-indigo-500 transition-all"></div>
              <div class="grid grid-cols-2 gap-3">
                <div><label class="block text-xs font-bold text-slate-600 dark:text-slate-300 mb-1.5 uppercase tracking-widest">Hora Inicio</label><input v-model="asignarForm.hora_inicio" type="time" class="w-full bg-slate-50 dark:bg-slate-700 border border-slate-300 dark:border-slate-600 rounded-xl py-2.5 px-3.5 text-sm font-bold text-slate-700 dark:text-slate-200 outline-none focus:ring-2 focus:ring-indigo-500/50 focus:border-indigo-500 transition-all"></div>
                <div><label class="block text-xs font-bold text-slate-600 dark:text-slate-300 mb-1.5 uppercase tracking-widest">Hora Fin</label><input v-model="asignarForm.hora_fin" type="time" class="w-full bg-slate-50 dark:bg-slate-700 border border-slate-300 dark:border-slate-600 rounded-xl py-2.5 px-3.5 text-sm font-bold text-slate-700 dark:text-slate-200 outline-none focus:ring-2 focus:ring-indigo-500/50 focus:border-indigo-500 transition-all"></div>
              </div>
              <div class="pt-2 space-y-3">
                <Checkbox v-model="asignarForm.mezclar_preguntas"><span class="text-sm text-slate-600 dark:text-slate-300">Mezclar orden de preguntas</span></Checkbox>
                <Checkbox v-model="asignarForm.mezclar_alternativas"><span class="text-sm text-slate-600 dark:text-slate-300">Mezclar alternativas</span></Checkbox>
              </div>
            </div>
            <div class="p-5 border-t border-slate-300 dark:border-slate-600 flex justify-end gap-3">
              <BaseButton variant="secondary" size="sm" @click="asignarModal = null">Cancelar</BaseButton>
              <BaseButton variant="primary" size="sm" :disabled="!codigoClaseIdMat" :loading="loadingAsignar" @click="confirmarAsignar">
                <template #icon><Send class="w-3.5 h-3.5" /></template>Asignar
              </BaseButton>
            </div>
          </div>
        </div>
      </Transition>
    </Teleport>
  </div>
</template>

<style scoped>
@keyframes robot-float-mat {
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

.animate-robot-mat {
  animation: robot-float-mat 4s ease-in-out infinite;
  transform-origin: center bottom;
}
</style>
