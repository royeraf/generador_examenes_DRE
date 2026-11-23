<script setup lang="ts">
import { computed } from 'vue'

interface DonutSegment {
  key: string
  label: string
  value: number
  color: string
}

const props = withDefaults(defineProps<{
  segments: DonutSegment[]
  centerValue: string
  centerLabel: string
  total?: number
  size?: number
  onDark?: boolean
}>(), {
  total: undefined,
  size: 176,
  onDark: false,
})

const RADIUS = 54
const CIRCUMFERENCE = 2 * Math.PI * RADIUS

const totalValue = computed(() =>
  props.total ?? props.segments.reduce((acc, segment) => acc + segment.value, 0),
)

const arcs = computed(() => {
  const total = totalValue.value
  if (!total) return []

  let offset = 0
  return props.segments
    .filter((segment) => segment.value > 0)
    .map((segment) => {
      const fraction = segment.value / total
      const visible = fraction * CIRCUMFERENCE
      const dash = Math.max(0.5, visible - (props.segments.length > 1 ? 3 : 0))
      const arc = {
        ...segment,
        dasharray: `${dash} ${CIRCUMFERENCE}`,
        dashoffset: -offset * CIRCUMFERENCE,
        pct: Math.round(fraction * 100),
      }
      offset += fraction
      return arc
    })
})
</script>

<template>
  <div class="relative inline-flex items-center justify-center shrink-0" :style="{ width: `${size}px`, height: `${size}px` }">
    <svg viewBox="0 0 128 128" class="w-full h-full -rotate-90" role="img" aria-label="Distribución de evaluaciones">
      <circle
        cx="64" cy="64" :r="RADIUS"
        fill="none" stroke="currentColor" stroke-width="13"
        :class="onDark ? 'text-white/15' : 'text-slate-100 dark:text-slate-800'"
      />
      <circle
        v-for="arc in arcs"
        :key="arc.key"
        cx="64" cy="64" :r="RADIUS"
        fill="none"
        :stroke="arc.color"
        stroke-width="13"
        stroke-linecap="butt"
        :stroke-dasharray="arc.dasharray"
        :stroke-dashoffset="arc.dashoffset"
        class="transition-all duration-1000"
      >
        <title>{{ arc.label }}: {{ arc.value }} ({{ arc.pct }}%)</title>
      </circle>
    </svg>
    <div class="absolute inset-0 flex flex-col items-center justify-center pointer-events-none">
      <span class="text-4xl font-black tabular-nums leading-none" :class="onDark ? 'text-white' : 'text-slate-800 dark:text-white'">{{ centerValue }}</span>
      <span class="mt-2 text-[9px] font-black uppercase tracking-[0.18em] text-center px-4 leading-tight" :class="onDark ? 'text-white/65' : 'text-slate-400 dark:text-slate-500'">{{ centerLabel }}</span>
    </div>
  </div>
</template>
