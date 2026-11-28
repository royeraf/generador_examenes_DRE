<script setup lang="ts">
import { computed, type Component } from 'vue'

type Tone = 'teal' | 'indigo' | 'amber' | 'emerald' | 'violet' | 'rose' | 'sky'

const props = withDefaults(defineProps<{
  label: string
  value: number | string
  hint?: string
  suffix?: string
  icon: Component
  tone?: Tone
  badge?: string
  progress?: number
}>(), {
  hint: '',
  suffix: '',
  tone: 'indigo',
  badge: '',
  progress: undefined,
})

const tones: Record<Tone, {
  tile: string
  line: string
  bar: string
  badge: string
}> = {
  teal: {
    tile: 'bg-teal-50 dark:bg-teal-500/10 border-teal-100 dark:border-teal-500/20 text-teal-600 dark:text-teal-400',
    line: 'from-teal-400 to-emerald-500',
    bar: 'from-teal-400 to-emerald-500',
    badge: 'bg-teal-50 dark:bg-teal-500/10 text-teal-600 dark:text-teal-400',
  },
  indigo: {
    tile: 'bg-indigo-50 dark:bg-indigo-500/10 border-indigo-100 dark:border-indigo-500/20 text-indigo-600 dark:text-indigo-400',
    line: 'from-indigo-400 to-purple-500',
    bar: 'from-indigo-400 to-purple-500',
    badge: 'bg-indigo-50 dark:bg-indigo-500/10 text-indigo-600 dark:text-indigo-400',
  },
  amber: {
    tile: 'bg-amber-50 dark:bg-amber-500/10 border-amber-100 dark:border-amber-500/20 text-amber-600 dark:text-amber-400',
    line: 'from-amber-400 to-orange-500',
    bar: 'from-amber-400 to-orange-500',
    badge: 'bg-amber-50 dark:bg-amber-500/10 text-amber-600 dark:text-amber-400',
  },
  emerald: {
    tile: 'bg-emerald-50 dark:bg-emerald-500/10 border-emerald-100 dark:border-emerald-500/20 text-emerald-600 dark:text-emerald-400',
    line: 'from-emerald-400 to-teal-500',
    bar: 'from-emerald-400 to-teal-500',
    badge: 'bg-emerald-50 dark:bg-emerald-500/10 text-emerald-600 dark:text-emerald-400',
  },
  violet: {
    tile: 'bg-violet-50 dark:bg-violet-500/10 border-violet-100 dark:border-violet-500/20 text-violet-600 dark:text-violet-400',
    line: 'from-violet-400 to-purple-500',
    bar: 'from-violet-400 to-purple-500',
    badge: 'bg-violet-50 dark:bg-violet-500/10 text-violet-600 dark:text-violet-400',
  },
  rose: {
    tile: 'bg-rose-50 dark:bg-rose-500/10 border-rose-100 dark:border-rose-500/20 text-rose-600 dark:text-rose-400',
    line: 'from-rose-400 to-red-500',
    bar: 'from-rose-400 to-red-500',
    badge: 'bg-rose-50 dark:bg-rose-500/10 text-rose-600 dark:text-rose-400',
  },
  sky: {
    tile: 'bg-sky-50 dark:bg-sky-500/10 border-sky-100 dark:border-sky-500/20 text-sky-600 dark:text-sky-400',
    line: 'from-sky-400 to-blue-500',
    bar: 'from-sky-400 to-blue-500',
    badge: 'bg-sky-50 dark:bg-sky-500/10 text-sky-600 dark:text-sky-400',
  },
}

const tone = computed(() => tones[props.tone])
const progressValue = computed(() => Math.max(0, Math.min(100, props.progress ?? 0)))
</script>

<template>
  <div class="group relative overflow-hidden rounded-2xl border border-slate-300/60 dark:border-slate-800 bg-white dark:bg-slate-900 p-4 sm:p-5 shadow-sm transition-all duration-300 hover:-translate-y-0.5 hover:shadow-xl hover:shadow-indigo-500/10">
    <div class="absolute inset-x-0 top-0 h-1 bg-gradient-to-r opacity-80" :class="tone.line"></div>
    <div class="absolute -right-10 -top-12 w-28 h-28 rounded-full blur-3xl opacity-10 bg-gradient-to-br" :class="tone.line"></div>

    <div class="relative flex items-start justify-between gap-2 mb-3 sm:mb-4">
      <div class="w-10 h-10 sm:w-11 sm:h-11 rounded-xl flex items-center justify-center border shrink-0" :class="tone.tile">
        <component :is="icon" class="w-4 h-4 sm:w-5 sm:h-5" />
      </div>
      <span v-if="badge" class="hidden sm:inline-block text-[10px] font-black uppercase tracking-wider px-2 py-1 rounded-full" :class="tone.badge">
        {{ badge }}
      </span>
    </div>

    <p class="text-[9px] sm:text-[10px] font-black uppercase tracking-widest text-slate-400 dark:text-slate-500 mb-1 leading-tight">{{ label }}</p>
    <div class="flex items-baseline gap-1">
      <span class="text-2xl sm:text-3xl font-black text-slate-800 dark:text-white tabular-nums leading-none">{{ value }}</span>
      <span v-if="suffix" class="text-sm font-bold text-slate-400 dark:text-slate-500">{{ suffix }}</span>
    </div>
    <p v-if="hint" class="mt-1.5 text-[10px] sm:text-[11px] font-semibold text-slate-400 dark:text-slate-500 leading-snug line-clamp-2 sm:line-clamp-1">{{ hint }}</p>

    <div v-if="progress !== undefined" class="mt-4 h-1.5 rounded-full bg-slate-100 dark:bg-slate-800 overflow-hidden">
      <div class="h-full rounded-full bg-gradient-to-r transition-all duration-1000" :class="tone.bar" :style="{ width: `${progressValue}%` }"></div>
    </div>
  </div>
</template>
