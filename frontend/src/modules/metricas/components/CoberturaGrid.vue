<script setup lang="ts">
import { computed, ref, watch } from 'vue'
import { ChevronDown, ClipboardList, GraduationCap, School, Users } from 'lucide-vue-next'
import type { CoberturaItem } from '../types'

type Modo = 'territorio' | 'docente' | 'evaluacion'

const props = withDefaults(defineProps<{
  items: CoberturaItem[]
  modo?: Modo
  limite?: number
}>(), {
  modo: 'territorio',
  limite: 6,
})

const expandido = ref(false)
watch(() => props.items, () => { expandido.value = false })

const visibles = computed(() =>
  expandido.value ? props.items : props.items.slice(0, props.limite),
)
const restantes = computed(() => Math.max(0, props.items.length - props.limite))

const estados = {
  avanzado: {
    label: 'Avanzado',
    badge: 'bg-emerald-50 dark:bg-emerald-500/10 text-emerald-600 dark:text-emerald-400 border-emerald-100 dark:border-emerald-500/20',
    bar: 'from-emerald-400 to-teal-500',
    dot: 'bg-emerald-500',
  },
  en_proceso: {
    label: 'En proceso',
    badge: 'bg-amber-50 dark:bg-amber-500/10 text-amber-600 dark:text-amber-400 border-amber-100 dark:border-amber-500/20',
    bar: 'from-amber-400 to-orange-500',
    dot: 'bg-amber-500',
  },
  inicial: {
    label: 'Inicial',
    badge: 'bg-orange-50 dark:bg-orange-500/10 text-orange-600 dark:text-orange-400 border-orange-100 dark:border-orange-500/20',
    bar: 'from-orange-400 to-rose-500',
    dot: 'bg-orange-500',
  },
  sin_actividad: {
    label: 'Sin actividad',
    badge: 'bg-slate-100 dark:bg-slate-800 text-slate-500 dark:text-slate-400 border-slate-200 dark:border-slate-700',
    bar: 'from-slate-300 to-slate-400 dark:from-slate-600 dark:to-slate-500',
    dot: 'bg-slate-400',
  },
} as const

function estadoConfig(item: CoberturaItem) {
  if (props.modo === 'evaluacion' && item.estado === 'sin_actividad' && (item.participantes ?? 0) > 0) {
    return estados.en_proceso
  }
  if (props.modo === 'docente' && item.estado === 'sin_actividad') {
    if (item.asignaciones > 0) return { ...estados.inicial, label: 'En inicio' }
    if ((item.examenes ?? 0) > 0) return { ...estados.sin_actividad, label: 'Sin avance' }
  }
  return estados[item.estado] ?? estados.sin_actividad
}

function rankClasses(index: number): string {
  if (index === 0) return 'bg-amber-100 dark:bg-amber-500/15 text-amber-700 dark:text-amber-300 ring-amber-200 dark:ring-amber-500/30'
  if (index === 1) return 'bg-slate-200 dark:bg-slate-700 text-slate-600 dark:text-slate-200 ring-slate-300 dark:ring-slate-600'
  if (index === 2) return 'bg-orange-100 dark:bg-orange-500/15 text-orange-700 dark:text-orange-300 ring-orange-200 dark:ring-orange-500/30'
  return 'bg-slate-100 dark:bg-slate-800 text-slate-400 dark:text-slate-500 ring-slate-200 dark:ring-slate-700'
}

function areaLabel(area: string | null): string {
  return area === 'lectura' ? 'Comunicación' : area === 'matematica' ? 'Matemática' : 'Evaluación'
}

function plural(cantidad: number, singular: string, pluralForm: string): string {
  return `${cantidad} ${cantidad === 1 ? singular : pluralForm}`
}
</script>

<template>
  <div>
    <div v-if="visibles.length" class="grid grid-cols-1 sm:grid-cols-2 xl:grid-cols-3 gap-3 md:gap-4">
      <article
        v-for="(item, index) in visibles"
        :key="item.id"
        class="group relative overflow-hidden rounded-2xl border border-slate-300/60 dark:border-slate-800 bg-white dark:bg-slate-900 p-4 shadow-sm transition-all duration-300 hover:-translate-y-0.5 hover:shadow-lg hover:shadow-indigo-500/10"
      >
        <div class="absolute inset-x-0 top-0 h-0.5 bg-gradient-to-r opacity-70" :class="estadoConfig(item).bar"></div>

        <div class="flex items-start gap-3">
          <span
            v-if="modo !== 'evaluacion'"
            class="w-8 h-8 rounded-lg ring-1 flex items-center justify-center text-xs font-black shrink-0"
            :class="rankClasses(index)"
          >{{ index + 1 }}</span>
          <span
            v-else
            class="w-8 h-8 rounded-lg flex items-center justify-center shrink-0 border"
            :class="item.area === 'lectura'
              ? 'bg-teal-50 dark:bg-teal-500/10 border-teal-100 dark:border-teal-500/20 text-teal-600 dark:text-teal-400'
              : 'bg-indigo-50 dark:bg-indigo-500/10 border-indigo-100 dark:border-indigo-500/20 text-indigo-600 dark:text-indigo-400'"
          >
            <ClipboardList v-if="modo === 'evaluacion'" class="w-4 h-4" />
          </span>

          <div class="min-w-0 flex-1">
            <div class="flex items-start justify-between gap-2">
              <h4 class="text-sm font-black text-slate-800 dark:text-white leading-tight line-clamp-2" :title="item.nombre">{{ item.nombre }}</h4>
              <span
                class="hidden min-[440px]:inline-flex shrink-0 items-center gap-1 rounded-full border px-2 py-0.5 text-[9px] font-black uppercase tracking-wide"
                :class="estadoConfig(item).badge"
              >
                <span class="w-1.5 h-1.5 rounded-full" :class="estadoConfig(item).dot"></span>
                {{ estadoConfig(item).label }}
              </span>
            </div>
            <p class="mt-0.5 text-[11px] font-semibold text-slate-400 dark:text-slate-500 truncate">
              <template v-if="modo === 'evaluacion'">{{ item.detalle || 'Sin grado' }}</template>
              <template v-else>{{ item.detalle || (modo === 'docente' ? 'Docente de la institución' : 'Institución educativa') }}</template>
            </p>
            <span
              class="mt-1.5 inline-flex min-[440px]:hidden items-center gap-1 rounded-full border px-2 py-0.5 text-[9px] font-black uppercase tracking-wide"
              :class="estadoConfig(item).badge"
            >
              <span class="w-1.5 h-1.5 rounded-full" :class="estadoConfig(item).dot"></span>
              {{ estadoConfig(item).label }}
            </span>
          </div>
        </div>

        <div class="mt-4 flex items-end justify-between gap-3">
          <div>
            <p class="text-[9px] font-black uppercase tracking-widest text-slate-400 dark:text-slate-500">
              {{ modo === 'evaluacion' ? 'Completado' : 'Avance' }}
            </p>
            <p class="text-2xl font-black text-slate-800 dark:text-white tabular-nums leading-none mt-0.5">{{ item.avance_pct }}%</p>
          </div>
          <div class="text-right">
            <p class="text-[10px] font-bold text-slate-500 dark:text-slate-400 tabular-nums">
              <template v-if="modo === 'evaluacion'">{{ item.completados }} / {{ plural(item.participantes ?? 0, 'estudiante', 'estudiantes') }}</template>
              <template v-else>{{ item.completados }} / {{ plural(item.asignaciones, 'evaluación', 'evaluaciones') }}</template>
            </p>
            <p v-if="modo === 'evaluacion'" class="text-[10px] font-bold text-slate-400 dark:text-slate-500 mt-0.5">
              <template v-if="item.nota_promedio !== null">Nota promedio <span class="text-slate-700 dark:text-slate-200 font-black">{{ item.nota_promedio }}</span></template>
              <template v-else>Sin notas registradas</template>
            </p>
            <p v-else-if="modo === 'docente'" class="text-[10px] font-bold text-slate-400 dark:text-slate-500 mt-0.5">
              {{ plural(item.examenes ?? 0, 'evaluación generada', 'evaluaciones generadas') }}
            </p>
          </div>
        </div>

        <div class="mt-2.5 h-1.5 rounded-full bg-slate-100 dark:bg-slate-800 overflow-hidden">
          <div class="h-full rounded-full bg-gradient-to-r transition-all duration-1000" :class="estadoConfig(item).bar" :style="{ width: `${item.avance_pct}%` }"></div>
        </div>

        <div class="mt-3 flex flex-wrap items-center gap-2">
          <template v-if="modo === 'evaluacion'">
            <span
              class="inline-flex items-center gap-1 rounded-full px-2 py-0.5 text-[9px] font-black uppercase tracking-wide"
              :class="item.area === 'lectura'
                ? 'bg-teal-50 dark:bg-teal-500/10 text-teal-600 dark:text-teal-400'
                : 'bg-indigo-50 dark:bg-indigo-500/10 text-indigo-600 dark:text-indigo-400'"
            >{{ areaLabel(item.area) }}</span>
          </template>
          <template v-else-if="modo === 'docente'">
            <span class="inline-flex items-center gap-1 text-[10px] font-bold text-slate-500 dark:text-slate-400">
              <ClipboardList class="w-3 h-3 text-slate-400" />
              {{ plural(item.asignaciones, 'asignada', 'asignadas') }}
            </span>
            <span class="inline-flex items-center gap-1 text-[10px] font-bold text-slate-500 dark:text-slate-400">
              <Users class="w-3 h-3 text-slate-400" />
              {{ plural(item.estudiantes, 'estudiante', 'estudiantes') }}
            </span>
          </template>
          <template v-else>
            <span class="inline-flex items-center gap-1 text-[10px] font-bold text-slate-500 dark:text-slate-400">
              <Users class="w-3 h-3 text-slate-400" />
              {{ plural(item.docentes, 'docente', 'docentes') }}
            </span>
            <span class="inline-flex items-center gap-1 text-[10px] font-bold text-slate-500 dark:text-slate-400">
              <GraduationCap class="w-3 h-3 text-slate-400" />
              {{ plural(item.estudiantes, 'estudiante', 'estudiantes') }}
            </span>
            <span v-if="item.instituciones > 0" class="inline-flex items-center gap-1 text-[10px] font-bold text-slate-500 dark:text-slate-400">
              <School class="w-3 h-3 text-slate-400" />
              {{ item.instituciones }} IE
            </span>
          </template>
        </div>
      </article>
    </div>

    <div v-else class="flex flex-col items-center justify-center text-center px-6 py-14 rounded-2xl border border-dashed border-slate-300 dark:border-slate-800 bg-slate-50/60 dark:bg-slate-900/40">
      <div class="w-14 h-14 rounded-2xl bg-white dark:bg-slate-800 flex items-center justify-center mb-3 shadow-sm">
        <School class="w-7 h-7 text-slate-300 dark:text-slate-600" />
      </div>
      <p class="text-xs font-black uppercase tracking-widest text-slate-400 dark:text-slate-500">Sin datos de cobertura</p>
      <p class="text-[11px] font-semibold text-slate-400 dark:text-slate-500 mt-1 max-w-xs">Cuando existan evaluaciones asignadas en este ámbito, aparecerán aquí.</p>
    </div>

    <div v-if="restantes > 0" class="mt-4 flex justify-center">
      <button
        type="button"
        class="inline-flex items-center gap-2 rounded-xl border border-slate-300 dark:border-slate-700 bg-white dark:bg-slate-900 px-4 py-2 text-xs font-bold text-slate-600 dark:text-slate-300 hover:bg-slate-50 dark:hover:bg-slate-800 transition-colors cursor-pointer"
        @click="expandido = !expandido"
      >
        {{ expandido ? 'Mostrar menos' : `Ver ${restantes} más` }}
        <ChevronDown class="w-3.5 h-3.5 transition-transform" :class="{ 'rotate-180': expandido }" />
      </button>
    </div>
  </div>
</template>
