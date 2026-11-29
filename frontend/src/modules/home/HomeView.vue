<script setup lang="ts">
import { ref, computed, onMounted, watch } from 'vue';
import {
  BookOpen, Calculator, Sparkles, GraduationCap, Users, ArrowRight,
  BarChart3, Building2, MapPin, ClipboardList, Loader2, ChevronRight, School,
  Check, GripVertical, UserCog, Activity,
  LayoutGrid, RotateCcw, List, MessageSquareWarning, Pencil, X
} from 'lucide-vue-next';
import { useRouter } from 'vue-router';
import { useAuthStore } from '../../stores/auth';
import UserBadge from '../../shared/components/UserBadge.vue';
import Footer from '../../shared/components/Footer.vue';
import ReporteIncidente from './components/ReporteIncidente.vue';
import { Toast } from '../../shared/utils/swal';
import logoDre from '../../assets/logo.png';

const router = useRouter();
const auth = useAuthStore();
const isLoading = ref(true);

console.log('[HomeView] setup:', {
  hasUser: !!auth.user,
  userRole: auth.userRole,
  isLoading: isLoading.value,
  token: !!auth.token,
  canAccessLecto: auth.canAccessLectosistem,
  isAdmin: auth.isAdmin,
});

onMounted(async () => {
  console.log('[HomeView] onMounted START');
  if (!auth.token) {
    router.push('/login');
    return;
  }
  try {
    await auth.fetchMe();
    console.log('[HomeView] fetchMe OK:', { userRole: auth.userRole, canAccessLecto: auth.canAccessLectosistem, isAdmin: auth.isAdmin });
  } catch (err) {
    console.error('[HomeView] fetchMe FAILED:', err);
    if (!auth.isAuthenticated) { router.push('/login'); return; }
  } finally {
    isLoading.value = false;
  }
});

interface NavItem {
  label: string;
  sub: string;
  icon: any;
  color: string;
  route: string;
}

const managementItems = computed<NavItem[]>(() => {
  const items: NavItem[] = [];
  if (auth.isDocente || auth.isAuxiliar) {
    items.push({ label: 'Mis Estudiantes', sub: 'Registra estudiantes y sigue su progreso', icon: Users, color: 'from-teal-400 to-emerald-500', route: '/mis-estudiantes' });
    if (auth.canAccessCodigosClase) items.push({ label: 'Aulas', sub: 'Crea códigos para que se unan a tu aula', icon: School, color: 'from-indigo-400 to-purple-500', route: '/codigos-clase' });
    if (auth.canAccessAsignaciones) items.push({ label: 'Asignaciones', sub: 'Revisa los resultados de tus evaluaciones', icon: ClipboardList, color: 'from-violet-400 to-purple-500', route: '/asignaciones' });
    if (auth.canAccessMetricas) items.push({ label: 'Métricas', sub: 'Estadísticas de uso de la plataforma', icon: BarChart3, color: 'from-indigo-500 to-violet-600', route: '/admin/metricas' });
  }
  if (auth.isDirector) {
    items.push({ label: 'Mi Institución', sub: 'Estadísticas y detalle de tu institución', icon: Building2, color: 'from-teal-400 to-emerald-500', route: '/mi-institucion' });
    items.push({ label: 'Aulas', sub: 'Códigos de clase para matricular estudiantes', icon: School, color: 'from-indigo-400 to-purple-500', route: '/codigos-clase' });
    items.push({ label: 'Asignaciones', sub: 'Resultados de las evaluaciones de tu IE', icon: ClipboardList, color: 'from-rose-400 to-pink-500', route: '/asignaciones' });
    items.push({ label: 'Usuarios', sub: 'Administra cuentas de docentes y estudiantes', icon: Users, color: 'from-violet-400 to-pink-500', route: '/admin/usuarios' });
    if (auth.canAccessGestionEstudiantes) items.push({ label: 'Estudiantes', sub: 'Reasigna o elimina nóminas mal cargadas', icon: UserCog, color: 'from-amber-400 to-orange-500', route: '/gestion-estudiantes' });
    items.push({ label: 'Métricas', sub: 'Estadísticas de uso de la plataforma', icon: BarChart3, color: 'from-indigo-500 to-violet-600', route: '/admin/metricas' });
  }
  if (auth.isResponsableUGEL) {
    items.push({ label: 'Mi UGEL', sub: 'Estadísticas y detalle de tu UGEL', icon: MapPin, color: 'from-teal-400 to-emerald-500', route: '/mi-ugel' });
    items.push({ label: 'Instituciones', sub: 'Instituciones educativas de tu UGEL', icon: Building2, color: 'from-indigo-400 to-purple-500', route: '/admin/instituciones' });
    if (auth.canAccessGestionEstudiantes) items.push({ label: 'Estudiantes', sub: 'Reasigna o elimina nóminas mal cargadas', icon: UserCog, color: 'from-amber-400 to-orange-500', route: '/gestion-estudiantes' });
    items.push({ label: 'Métricas', sub: 'Estadísticas de uso de la plataforma', icon: BarChart3, color: 'from-violet-400 to-pink-500', route: '/admin/metricas' });
  }
  if (auth.isEspecialista) {
    if (auth.canAccessGestionCurricular) {
      items.push({ label: 'Gestión Curricular', sub: 'Administra desempeños y capacidades por área', icon: BookOpen, color: 'from-teal-400 to-emerald-500', route: '/admin' });
    }
    if (auth.canAccessAdminUgeles) items.push({ label: 'UGELes', sub: 'Administra las UGELes del sistema', icon: MapPin, color: 'from-teal-500 to-cyan-600', route: '/admin/ugeles' });
    if (auth.canAccessAdminInstituciones) items.push({ label: 'Instituciones', sub: 'Instituciones educativas del sistema', icon: Building2, color: 'from-indigo-400 to-blue-500', route: '/admin/instituciones' });
    if (auth.canAccessAdminUsuarios) items.push({ label: 'Usuarios', sub: 'Crea y administra las cuentas de acceso', icon: Users, color: 'from-violet-400 to-pink-500', route: '/admin/usuarios' });
    if (auth.canAccessGestionEstudiantes) items.push({ label: 'Estudiantes', sub: 'Reasigna o elimina nóminas mal cargadas', icon: UserCog, color: 'from-amber-400 to-orange-500', route: '/gestion-estudiantes' });
    if (auth.canAccessMetricas) items.push({ label: 'Métricas', sub: 'Estadísticas de uso de la plataforma', icon: BarChart3, color: 'from-indigo-500 to-violet-600', route: '/admin/metricas' });
    if (auth.canAccessMonitoreo) items.push({ label: 'Monitoreo', sub: 'Sesiones activas y accesos en tiempo real', icon: Activity, color: 'from-rose-500 to-red-600', route: '/admin/monitoreo' });
    items.push({ label: 'Reportes', sub: 'Incidentes y sugerencias de los usuarios', icon: MessageSquareWarning, color: 'from-amber-400 to-orange-500', route: '/admin/reportes' });
    if (auth.canAccessCodigosClase) items.push({ label: 'Aulas', sub: 'Códigos de clase para matricular estudiantes', icon: School, color: 'from-teal-400 to-emerald-500', route: '/codigos-clase' });
    if (auth.canAccessAsignaciones) items.push({ label: 'Asignaciones', sub: 'Resultados de las evaluaciones asignadas', icon: ClipboardList, color: 'from-violet-400 to-purple-500', route: '/asignaciones' });
  }
  return items;
});

const hasModules = computed(() => auth.canAccessLectosistem || auth.canAccessMatsistem);
const hasManagement = computed(() => managementItems.value.length > 0);

const saludo = computed(() => {
  const h = new Date().getHours();
  if (h >= 6 && h < 12) return 'Buenos días';
  if (h >= 12 && h < 19) return 'Buenas tardes';
  return 'Buenas noches';
});

const nombreCompleto = computed(() => {
  const u = auth.user;
  if (!u) return '';
  const partes = [u.nombres, u.apellidos].filter(Boolean).join(' ');
  return partes || (u as any).dni || '';
});

// Drag and drop / Reorder state
const isReorganizing = ref(false);
/** Orden que había al entrar en modo edición (para "Cancelar"). */
const ordenAntesDeEditar = ref<NavItem[]>([]);
const dragIndex = ref<number | null>(null);
const dragOverIndex = ref<number | null>(null);
const orderedManagementItems = ref<NavItem[]>([]);

// Vista de los módulos de gestión: cuadrícula compacta o listado
type ManagementViewMode = 'grid' | 'list';
const viewMode = ref<ManagementViewMode>(
  localStorage.getItem('sieva_mgmt_view') === 'list' ? 'list' : 'grid'
);

const toggleViewMode = () => {
  viewMode.value = viewMode.value === 'grid' ? 'list' : 'grid';
  localStorage.setItem('sieva_mgmt_view', viewMode.value);
};

const saveOrder = () => {
  const userKey = auth.user?.dni || auth.userRole || 'guest';
  const order = orderedManagementItems.value.map(item => item.route);
  localStorage.setItem(`sieva_mgmt_order_${userKey}`, JSON.stringify(order));
};

const loadAndApplyOrder = () => {
  const defaultItems = [...managementItems.value];
  const userKey = auth.user?.dni || auth.userRole || 'guest';
  const savedOrderRaw = localStorage.getItem(`sieva_mgmt_order_${userKey}`);
  if (savedOrderRaw) {
    try {
      const savedOrder = JSON.parse(savedOrderRaw) as string[];
      const sorted: NavItem[] = [];
      savedOrder.forEach(route => {
        const item = defaultItems.find(i => i.route === route);
        if (item) {
          sorted.push(item);
        }
      });
      defaultItems.forEach(item => {
        if (!sorted.some(s => s.route === item.route)) {
          sorted.push(item);
        }
      });
      orderedManagementItems.value = sorted;
      return;
    } catch (e) {
      console.error('Error parsing saved management order', e);
    }
  }
  orderedManagementItems.value = defaultItems;
};

// Listen to computed changes to initialize/sync ordering
watch(managementItems, () => {
  loadAndApplyOrder();
}, { immediate: true });

const toggleReorganize = () => {
  if (isReorganizing.value) {
    saveOrder();
    isReorganizing.value = false;
  } else {
    // Foto del orden actual: "Cancelar" vuelve aquí sin dejar rastro.
    ordenAntesDeEditar.value = [...orderedManagementItems.value];
    isReorganizing.value = true;
  }
};

const cancelarReorganize = () => {
  // El arrastre ya persiste en cada drop, así que deshacer exige volver a
  // guardar el orden que había al entrar en el modo edición.
  orderedManagementItems.value = [...ordenAntesDeEditar.value];
  saveOrder();
  dragIndex.value = null;
  dragOverIndex.value = null;
  isReorganizing.value = false;
};

const resetOrder = () => {
  // Vuelve al orden original, lo persiste y cierra el modo reorganización.
  orderedManagementItems.value = [...managementItems.value];
  saveOrder();
  isReorganizing.value = false;
  Toast.fire({ icon: 'success', title: 'Organización restablecida' });
};

const onDragStart = (index: number, event: DragEvent) => {
  if (!isReorganizing.value) return;
  dragIndex.value = index;
  if (event.dataTransfer) {
    event.dataTransfer.effectAllowed = 'move';
    event.dataTransfer.setData('text/plain', index.toString());
  }
};

const onDragOver = (index: number, event: DragEvent) => {
  if (!isReorganizing.value) return;
  event.preventDefault();
  if (event.dataTransfer) event.dataTransfer.dropEffect = 'move';
  if (dragIndex.value === null || dragIndex.value === index) return;

  // Reordena en vivo: la tarjeta arrastrada ocupa el hueco y sigue al cursor.
  const items = [...orderedManagementItems.value];
  const [draggedItem] = items.splice(dragIndex.value, 1);
  if (!draggedItem) return;
  items.splice(index, 0, draggedItem);
  orderedManagementItems.value = items;
  dragIndex.value = index;
  dragOverIndex.value = index;
};

const onDrop = (_index: number, event: DragEvent) => {
  if (!isReorganizing.value) return;
  event.preventDefault();
  saveOrder();
  dragIndex.value = null;
  dragOverIndex.value = null;
};

const onDragEnd = () => {
  if (isReorganizing.value && dragIndex.value !== null) saveOrder();
  dragIndex.value = null;
  dragOverIndex.value = null;
};
</script>

<template>
  <div class="min-h-screen flex flex-col bg-slate-50 dark:bg-slate-950 transition-colors duration-300">

    <!-- Loading overlay -->
    <div v-if="isLoading"
      class="fixed inset-0 z-[200] flex flex-col items-center justify-center bg-slate-50/95 dark:bg-slate-950/95">
      <Loader2 class="w-7 h-7 animate-spin text-teal-500 mb-2" />
      <p class="text-sm text-slate-500 dark:text-slate-400">Cargando...</p>
    </div>

    <!-- Subtle background -->
    <div class="fixed inset-0 pointer-events-none overflow-hidden">
      <div class="absolute top-0 left-1/4 w-96 h-96 bg-teal-400/6 dark:bg-teal-500/4 rounded-full blur-3xl"></div>
      <div class="absolute bottom-0 right-1/4 w-96 h-96 bg-indigo-400/6 dark:bg-indigo-500/4 rounded-full blur-3xl">
      </div>
    </div>

    <!-- Header -->
    <header
      class="sticky top-0 z-40 border-b border-slate-300/80 dark:border-slate-800 bg-white/90 dark:bg-slate-900/90 backdrop-blur-sm shrink-0">
      <div class="max-w-6xl mx-auto px-4 sm:px-6 h-14 flex items-center justify-between gap-4">
        <div class="flex items-center gap-3">
          <div class="relative w-8 h-8 shrink-0">
            <div class="absolute -inset-0.5 bg-gradient-to-r from-teal-500 to-indigo-600 rounded-lg blur opacity-25">
            </div>
            <div
              class="absolute inset-0 flex items-center justify-center p-1.5 bg-white dark:bg-slate-800 rounded-lg border border-slate-300 dark:border-slate-700 overflow-hidden">
              <GraduationCap class="absolute w-4 h-4 text-teal-600 dark:text-teal-400 animate-logo-cycle-1" />
              <div class="absolute logo-gradient-display-static w-4 h-4 animate-logo-cycle-2"
                :style="{ 'mask-image': `url(${logoDre})`, '-webkit-mask-image': `url(${logoDre})` }"></div>
            </div>
          </div>
          <div class="hidden sm:flex items-baseline gap-2">
            <span class="shimmer-text text-sm font-black tracking-tight">SIEVA</span>
          </div>
        </div>
        <UserBadge />
      </div>
    </header>

    <!-- Main content -->
    <main v-if="!isLoading" class="relative z-10 flex-1 max-w-6xl w-full mx-auto px-4 sm:px-6 pt-6 sm:pt-8 pb-20 sm:pb-24">

      <!-- Greeting row -->
      <div class="flex items-center justify-between mb-6 sm:mb-8 animate-fade-in">
        <div>
          <p class="text-xs text-slate-400 dark:text-slate-500 mb-0.5">{{ saludo }},</p>
          <h1 class="text-base sm:text-lg font-bold text-slate-800 dark:text-white tracking-tight leading-tight">
            {{ nombreCompleto }}
          </h1>
        </div>
        <div class="hidden sm:block text-right">
          <p class="shimmer-text text-xl font-black tracking-tight leading-none">SIEVA</p>
          <p class="text-[11px] text-slate-400 dark:text-slate-500 font-medium mt-0.5 leading-tight">Sistema Integrado
            de Evaluación en Aula</p>
        </div>
      </div>

      <!-- Workspace grid -->
      <div class="grid gap-6" :class="hasModules && hasManagement ? 'lg:grid-cols-[1fr_300px]' : ''">

        <!-- Módulos IA -->
        <section v-if="hasModules" class="space-y-3">
          <div class="flex items-center gap-2 mb-4">
            <Sparkles class="w-4 h-4 text-slate-400" />
            <span class="text-xs font-bold text-slate-400 dark:text-slate-500 uppercase tracking-widest">Módulos con
              IA</span>
          </div>

          <div class="grid grid-cols-1 sm:grid-cols-2 gap-3">
 
             <!-- LectoSistem -->
             <button v-if="auth.canAccessLectosistem" @click="router.push('/lectosistem')"
               class="module-card-teal cursor-pointer group relative bg-white dark:bg-slate-900 rounded-2xl p-3.5 sm:p-5 text-left overflow-hidden flex flex-col gap-3 sm:gap-4 border border-slate-300 dark:border-slate-800 hover:border-teal-200 dark:hover:border-teal-700/60 shadow-sm hover:shadow-lg hover:shadow-teal-500/10 transition-all duration-200 animate-slide-up"
               style="animation-delay:0ms">
               <div class="card-overlay absolute inset-0 rounded-2xl pointer-events-none"></div>
               <div class="card-line absolute bottom-0 left-6 right-6 h-[2px] rounded-full pointer-events-none"></div>
               <div
                 class="absolute -right-3 -bottom-3 pointer-events-none opacity-[0.05] group-hover:opacity-[0.10] transition-opacity">
                 <BookOpen class="w-24 h-24 text-teal-500" />
               </div>
               <div class="flex items-center justify-between flex-wrap gap-2 relative z-10">
                 <div
                   class="card-icon-teal w-10 h-10 rounded-xl bg-gradient-to-br from-teal-400 to-emerald-500 flex items-center justify-center shrink-0">
                   <BookOpen class="w-5 h-5 text-white" />
                 </div>
                 <span
                   class="hidden sm:inline-block text-[10px] font-bold text-teal-600 dark:text-teal-400 bg-teal-50 dark:bg-teal-900/30 px-2 py-0.5 rounded-full uppercase tracking-wide border border-teal-100 dark:border-teal-800/50 shrink-0">
                   Comunicación
                 </span>
               </div>
               <div class="relative z-10 flex-1">
                 <h2
                   class="text-base font-bold text-slate-800 dark:text-white mb-1 group-hover:text-teal-600 dark:group-hover:text-teal-400 transition-colors">
                   LectoSistem</h2>
                 <p class="text-xs text-slate-500 dark:text-slate-400 leading-relaxed">Genera exámenes de comprensión
                   lectora con niveles literal, inferencial y crítico.</p>
               </div>
               <div class="relative z-10 flex items-center gap-1.5 text-xs font-bold text-teal-600 dark:text-teal-400 shrink-0">
                 Ir al módulo
                 <ArrowRight class="w-3.5 h-3.5 group-hover:translate-x-1 transition-transform" />
               </div>
             </button>
 
             <!-- MatSistem -->
             <button v-if="auth.canAccessMatsistem" @click="router.push('/matsistem')"
               class="module-card-indigo cursor-pointer group relative bg-white dark:bg-slate-900 rounded-2xl p-3.5 sm:p-5 text-left overflow-hidden flex flex-col gap-3 sm:gap-4 border border-slate-300 dark:border-slate-800 hover:border-indigo-200 dark:hover:border-indigo-700/60 shadow-sm hover:shadow-lg hover:shadow-indigo-500/10 transition-all duration-200 animate-slide-up"
               style="animation-delay:80ms">
               <div class="card-overlay absolute inset-0 rounded-2xl pointer-events-none"></div>
               <div class="card-line absolute bottom-0 left-6 right-6 h-[2px] rounded-full pointer-events-none"></div>
               <div
                 class="absolute -right-3 -bottom-3 pointer-events-none opacity-[0.05] group-hover:opacity-[0.10] transition-opacity">
                 <Calculator class="w-24 h-24 text-indigo-500" />
               </div>
               <div class="flex items-center justify-between flex-wrap gap-2 relative z-10">
                 <div
                   class="card-icon-indigo w-10 h-10 rounded-xl bg-gradient-to-br from-indigo-400 to-purple-500 flex items-center justify-center shrink-0">
                   <Calculator class="w-5 h-5 text-white" />
                 </div>
                 <span
                   class="hidden sm:inline-block text-[10px] font-bold text-indigo-600 dark:text-indigo-400 bg-indigo-50 dark:bg-indigo-900/30 px-2 py-0.5 rounded-full uppercase tracking-wide border border-indigo-100 dark:border-indigo-800/50 shrink-0">
                   Matemática
                 </span>
               </div>
               <div class="relative z-10 flex-1">
                 <h2
                   class="text-base font-bold text-slate-800 dark:text-white mb-1 group-hover:text-indigo-600 dark:group-hover:text-indigo-400 transition-colors">
                   MatSistem</h2>
                 <p class="text-xs text-slate-500 dark:text-slate-400 leading-relaxed">Genera prácticas matemáticas por
                   competencia, capacidad y grado escolar.</p>
               </div>
               <div
                 class="relative z-10 flex items-center gap-1.5 text-xs font-bold text-indigo-600 dark:text-indigo-400 shrink-0">
                 Ir al módulo
                 <ArrowRight class="w-3.5 h-3.5 group-hover:translate-x-1 transition-transform" />
               </div>
             </button>
 
           </div>
        </section>

        <!-- Gestión -->
        <section v-if="hasManagement" class="space-y-2 w-full" :class="isReorganizing ? 'mgmt-editing' : ''">
          <div class="flex items-center justify-between gap-2 mb-3">
            <div class="flex items-center gap-1.5">
              <LayoutGrid class="w-3.5 h-3.5 text-slate-400" />
              <span class="text-xs font-bold text-slate-400 dark:text-slate-500 uppercase tracking-widest">Gestión</span>
            </div>
            <div class="flex items-center gap-1">
              <button
                type="button"
                :title="viewMode === 'grid' ? 'Ver como listado' : 'Ver como cuadrícula'"
                :aria-label="viewMode === 'grid' ? 'Ver como listado' : 'Ver como cuadrícula'"
                class="inline-flex items-center justify-center w-7 h-7 rounded-lg text-slate-400 dark:text-slate-500 bg-white dark:bg-slate-800 border border-slate-200 dark:border-slate-700 hover:bg-slate-50 dark:hover:bg-slate-700 hover:text-slate-600 dark:hover:text-slate-300 transition-colors cursor-pointer"
                @click="toggleViewMode"
              >
                <component :is="viewMode === 'grid' ? List : LayoutGrid" class="w-3.5 h-3.5" />
              </button>

              <!-- Reorganizar: solo lápiz -->
              <button
                v-if="!isReorganizing"
                type="button"
                title="Reorganizar accesos"
                aria-label="Reorganizar accesos"
                class="inline-flex items-center justify-center w-7 h-7 rounded-lg text-slate-400 dark:text-slate-500 bg-white dark:bg-slate-800 border border-slate-200 dark:border-slate-700 hover:bg-slate-50 dark:hover:bg-slate-700 hover:text-slate-600 dark:hover:text-slate-300 transition-colors cursor-pointer"
                @click="toggleReorganize"
              >
                <Pencil class="w-3.5 h-3.5" />
              </button>

              <!-- En edición: restablecer · cancelar · confirmar -->
              <template v-else>
                <button
                  type="button"
                  title="Restablecer orden predeterminado"
                  aria-label="Restablecer orden predeterminado"
                  class="inline-flex items-center justify-center w-7 h-7 rounded-lg text-slate-400 dark:text-slate-500 bg-white dark:bg-slate-800 border border-slate-200 dark:border-slate-700 hover:bg-slate-50 dark:hover:bg-slate-700 hover:text-slate-600 dark:hover:text-slate-300 transition-colors cursor-pointer"
                  @click="resetOrder"
                >
                  <RotateCcw class="w-3.5 h-3.5" />
                </button>
                <button
                  type="button"
                  title="Cancelar sin guardar"
                  aria-label="Cancelar sin guardar"
                  class="inline-flex items-center justify-center w-7 h-7 rounded-lg text-slate-400 dark:text-slate-500 bg-white dark:bg-slate-800 border border-slate-200 dark:border-slate-700 hover:bg-slate-50 dark:hover:bg-slate-700 hover:text-rose-500 dark:hover:text-rose-400 transition-colors cursor-pointer"
                  @click="cancelarReorganize"
                >
                  <X class="w-3.5 h-3.5" />
                </button>
                <button
                  type="button"
                  title="Guardar orden"
                  aria-label="Guardar orden"
                  class="inline-flex items-center justify-center w-7 h-7 rounded-lg text-white bg-teal-500 border border-teal-500 hover:bg-teal-600 hover:border-teal-600 shadow-sm transition-colors cursor-pointer"
                  @click="toggleReorganize"
                >
                  <Check class="w-3.5 h-3.5" />
                </button>
              </template>
            </div>
          </div>

          <p
            v-if="isReorganizing"
            class="flex items-center gap-1 text-[10px] text-slate-400 dark:text-slate-500 mb-2"
          >
            <GripVertical class="w-3 h-3 shrink-0" />
            Arrastra para reordenar
          </p>

          <!-- Vista cuadrícula -->
          <div
            v-if="viewMode === 'grid'"
            class="grid grid-cols-3 gap-2"
            :class="isReorganizing ? 'rounded-xl border-2 border-teal-400/70 bg-teal-50/30 p-2 -m-2 dark:border-teal-500/50 dark:bg-teal-950/10' : ''"
          >
            <div
              v-for="(item, i) in orderedManagementItems"
              :key="item.route"
              :draggable="isReorganizing"
              @dragstart="onDragStart(i, $event)"
              @dragover="onDragOver(i, $event)"
              @drop="onDrop(i, $event)"
              @dragend="onDragEnd"
              @click="!isReorganizing && router.push(item.route)"
              class="mgmt-card select-none group relative flex flex-col items-center justify-center gap-2 px-1.5 py-3 aspect-square rounded-xl bg-white dark:bg-slate-900 shadow-sm transition-all duration-150 will-change-transform"
              :class="[
                isReorganizing
                  ? 'cursor-grab active:cursor-grabbing border-2 border-dashed border-teal-400/80 bg-teal-50/40 shadow-[0_0_0_3px_rgba(20,184,166,0.10)] hover:border-teal-500 hover:shadow-md dark:border-teal-500/70 dark:bg-teal-950/20'
                  : 'cursor-pointer border border-slate-300 dark:border-slate-800 hover:z-20 hover:border-teal-300 dark:hover:border-teal-700 hover:shadow-md hover:-translate-y-0.5',
                dragIndex === i ? 'z-30 scale-[1.05] -rotate-2 !border-solid !border-teal-500 !bg-white shadow-xl shadow-teal-500/30 dark:!bg-slate-800' : '',
                dragOverIndex === i && dragIndex !== i ? 'ring-2 ring-teal-500/70 bg-teal-50/60 dark:bg-teal-950/30' : ''
              ]"
            >
              <!-- Drag Handle -->
              <GripVertical
                v-if="isReorganizing"
                class="absolute top-1 right-1 w-3 h-3 text-slate-400 dark:text-slate-600" />

              <!-- Icon -->
              <div
                class="w-9 h-9 rounded-lg bg-gradient-to-br shrink-0 flex items-center justify-center shadow-sm mgmt-icon"
                :class="item.color">
                <component :is="item.icon" class="w-4 h-4 text-white" />
              </div>

              <p class="w-full text-center text-[10px] font-bold text-slate-700 dark:text-slate-200 leading-tight line-clamp-2">
                {{ item.label }}
              </p>

              <!-- Tooltip con la descripción del módulo -->
              <div
                v-if="!isReorganizing"
                role="tooltip"
                class="pointer-events-none absolute top-full z-30 mt-2 hidden w-max max-w-[180px] translate-y-1 rounded-lg bg-slate-800 px-2.5 py-1.5 text-center text-[10px] font-semibold leading-snug text-white opacity-0 shadow-lg shadow-slate-900/25 ring-1 ring-black/5 transition-all duration-150 group-hover:translate-y-0 group-hover:opacity-100 sm:block dark:bg-slate-700 dark:text-slate-100"
                :class="i % 3 === 0 ? 'left-0' : i % 3 === 2 ? 'right-0' : 'left-1/2 -translate-x-1/2'"
              >
                {{ item.sub }}
                <span
                  class="absolute bottom-full h-2 w-2 -translate-y-1 rotate-45 bg-slate-800 dark:bg-slate-700"
                  :class="i % 3 === 0 ? 'left-[43px]' : i % 3 === 2 ? 'right-[43px]' : 'left-1/2 -ml-1'"></span>
              </div>
            </div>
          </div>

          <!-- Vista listado -->
          <div
            v-else
            class="bg-white dark:bg-slate-900 rounded-2xl overflow-hidden shadow-sm divide-y divide-slate-200 dark:divide-slate-800"
            :class="isReorganizing
              ? 'border-2 border-teal-400/70 ring-2 ring-teal-500/20 dark:border-teal-500/50'
              : 'border border-slate-300 dark:border-slate-800'"
          >
            <div
              v-for="(item, i) in orderedManagementItems"
              :key="item.route"
              :draggable="isReorganizing"
              @dragstart="onDragStart(i, $event)"
              @dragover="onDragOver(i, $event)"
              @drop="onDrop(i, $event)"
              @dragend="onDragEnd"
              @click="!isReorganizing && router.push(item.route)"
              class="mgmt-card select-none group flex items-center gap-2.5 px-3 py-2.5 transition-colors duration-150"
              :class="[
                isReorganizing
                  ? 'cursor-grab active:cursor-grabbing hover:bg-slate-50/50 dark:hover:bg-slate-800/30'
                  : 'cursor-pointer hover:bg-slate-50 dark:hover:bg-slate-800/60',
                dragIndex === i ? 'z-10 !bg-teal-50 ring-2 ring-teal-500/60 shadow-md dark:!bg-teal-950/30' : '',
                dragOverIndex === i && dragIndex !== i ? 'bg-teal-50/50 dark:bg-teal-950/20' : ''
              ]"
            >
              <GripVertical
                v-if="isReorganizing"
                class="w-3.5 h-3.5 shrink-0 text-slate-400 dark:text-slate-600 cursor-grab" />

              <div
                class="w-8 h-8 rounded-lg bg-gradient-to-br shrink-0 flex items-center justify-center shadow-sm mgmt-icon"
                :class="item.color">
                <component :is="item.icon" class="w-4 h-4 text-white" />
              </div>

              <div class="flex-1 min-w-0">
                <p class="text-xs font-bold text-slate-700 dark:text-slate-200 leading-tight truncate">
                  {{ item.label }}
                </p>
                <p class="text-[10px] text-slate-400 dark:text-slate-500 leading-tight truncate">
                  {{ item.sub }}
                </p>
              </div>

              <ChevronRight
                v-if="!isReorganizing"
                class="w-3.5 h-3.5 text-slate-300 dark:text-slate-600 shrink-0 group-hover:text-teal-500 group-hover:translate-x-0.5 transition-all" />
            </div>
          </div>
        </section>

      </div>

    </main>

    <ReporteIncidente />

    <Footer fixed />
  </div>
</template>

<style scoped>
/* ── Entrance animations ──────────────────────────── */
.animate-fade-in {
  animation: fadeIn 0.4s ease-out both;
}

.animate-slide-up {
  animation: slideUp 0.45s cubic-bezier(0.34, 1.4, 0.64, 1) both;
}

@keyframes fadeIn {
  from {
    opacity: 0;
    transform: translateY(-6px);
  }

  to {
    opacity: 1;
    transform: translateY(0);
  }
}

@keyframes slideUp {
  from {
    opacity: 0;
    transform: translateY(16px);
  }

  to {
    opacity: 1;
    transform: translateY(0);
  }
}

/* ── Shimmer title ────────────────────────────────── */
.shimmer-text {
  background: linear-gradient(90deg, #14b8a6, #6366f1, #0ea5e9, #8b5cf6, #14b8a6);
  background-size: 250% auto;
  -webkit-background-clip: text;
  background-clip: text;
  color: transparent;
  animation: shimmerText 4s linear infinite;
}

.dark .shimmer-text {
  background: linear-gradient(90deg, #5eead4, #818cf8, #38bdf8, #a78bfa, #5eead4);
  background-size: 250% auto;
  -webkit-background-clip: text;
  background-clip: text;
  color: transparent;
  animation: shimmerText 4s linear infinite;
}

@keyframes shimmerText {
  0% {
    background-position: 0% center;
  }

  100% {
    background-position: 250% center;
  }
}

/* ── Module cards ─────────────────────────────────── */
.module-card-teal,
.module-card-indigo {
  will-change: transform;
}

.module-card-teal:hover {
  transform: translateY(-4px);
}

.module-card-indigo:hover {
  transform: translateY(-4px);
}

.module-card-teal .card-overlay {
  background: radial-gradient(ellipse at 15% 20%, rgba(20, 184, 166, 0.08) 0%, transparent 60%);
  opacity: 0;
  transition: opacity 0.15s;
}

.module-card-teal:hover .card-overlay {
  opacity: 1;
}

.module-card-indigo .card-overlay {
  background: radial-gradient(ellipse at 15% 20%, rgba(99, 102, 241, 0.08) 0%, transparent 60%);
  opacity: 0;
  transition: opacity 0.15s;
}

.module-card-indigo:hover .card-overlay {
  opacity: 1;
}

.module-card-teal .card-line {
  background: linear-gradient(90deg, transparent, rgba(20, 184, 166, 0.8), transparent);
  transform: scaleX(0);
  transition: transform 0.15s ease;
  transform-origin: center;
}

.module-card-teal:hover .card-line {
  transform: scaleX(1);
}

.module-card-indigo .card-line {
  background: linear-gradient(90deg, transparent, rgba(99, 102, 241, 0.8), rgba(168, 85, 247, 0.8), transparent);
  transform: scaleX(0);
  transition: transform 0.15s ease;
  transform-origin: center;
}

.module-card-indigo:hover .card-line {
  transform: scaleX(1);
}

.card-icon-teal {
  box-shadow: 0 4px 8px -2px rgba(20, 184, 166, 0.3);
  transition: transform 0.15s ease, box-shadow 0.15s ease;
}

.module-card-teal:hover .card-icon-teal {
  transform: scale(1.1) rotate(-5deg);
  box-shadow: 0 0 0 3px rgba(20, 184, 166, 0.2), 0 0 14px rgba(20, 184, 166, 0.35);
}

.card-icon-indigo {
  box-shadow: 0 4px 8px -2px rgba(99, 102, 241, 0.3);
  transition: transform 0.15s ease, box-shadow 0.15s ease;
}

.module-card-indigo:hover .card-icon-indigo {
  transform: scale(1.1) rotate(-5deg);
  box-shadow: 0 0 0 3px rgba(99, 102, 241, 0.2), 0 0 14px rgba(99, 102, 241, 0.35);
}

/* ── Management list ─────────────────────────────── */
.mgmt-icon {
  transition: transform 0.15s cubic-bezier(0.34, 1.56, 0.64, 1);
}

.mgmt-card:hover .mgmt-icon {
  transform: scale(1.12) rotate(-5deg);
}

/* ── Modo reorganización: iconos vibrando ─────────── */
.mgmt-editing .mgmt-icon {
  animation: mgmtWiggle 0.6s ease-in-out infinite;
  transform-origin: 50% 80%;
}

.mgmt-editing .mgmt-card:nth-child(3n + 1) .mgmt-icon {
  animation-delay: -0.15s;
}

.mgmt-editing .mgmt-card:nth-child(3n + 2) .mgmt-icon {
  animation-delay: -0.3s;
}

.mgmt-editing .mgmt-card:nth-child(3n) .mgmt-icon {
  animation-delay: -0.45s;
}

@keyframes mgmtWiggle {
  0%,
  100% {
    transform: rotate(-4deg) scale(1.04);
  }

  50% {
    transform: rotate(4deg) scale(1.04);
  }
}

@media (prefers-reduced-motion: reduce) {
  .mgmt-editing .mgmt-icon {
    animation: none;
  }
}

/* ── Logo cycle ───────────────────────────────────── */
.logo-gradient-display-static {
  background: linear-gradient(135deg, #14b8a6, #4f46e5);
  mask-size: contain;
  -webkit-mask-size: contain;
  mask-repeat: no-repeat;
  -webkit-mask-repeat: no-repeat;
  mask-position: center;
  -webkit-mask-position: center;
}

.dark .logo-gradient-display-static {
  background: linear-gradient(135deg, #5eead4, #818cf8);
}

@keyframes logoCycle1 {

  0%,
  42% {
    opacity: 1;
    transform: scale(1) rotate(0deg);
  }

  48%,
  92% {
    opacity: 0;
    transform: scale(0.5) rotate(-15deg);
  }

  98%,
  100% {
    opacity: 1;
    transform: scale(1) rotate(0deg);
  }
}

@keyframes logoCycle2 {

  0%,
  42% {
    opacity: 0;
    transform: scale(0.5) rotate(15deg);
  }

  48%,
  92% {
    opacity: 1;
    transform: scale(1) rotate(0deg);
  }

  98%,
  100% {
    opacity: 0;
    transform: scale(0.5) rotate(-15deg);
  }
}

.animate-logo-cycle-1 {
  animation: logoCycle1 10s infinite;
}

.animate-logo-cycle-2 {
  animation: logoCycle2 10s infinite;
}

</style>
