<script setup lang="ts">
import { computed, onBeforeUnmount, onMounted, ref } from 'vue'
import type { TendenciaPunto } from '../types'

const props = defineProps<{ data: TendenciaPunto[] }>()

const host = ref<HTMLDivElement | null>(null)
const width = ref(560)
const activeIndex = ref<number | null>(null)
let resizeObserver: ResizeObserver | null = null

const HEIGHT = 232
const MARGIN = { top: 16, right: 14, bottom: 28, left: 34 }

const gradientLectura = `tend-lectura-${Math.random().toString(36).slice(2, 8)}`
const gradientMatematica = `tend-mate-${Math.random().toString(36).slice(2, 8)}`

onMounted(() => {
  if (!host.value) return
  resizeObserver = new ResizeObserver((entries) => {
    const nextWidth = entries[0]?.contentRect.width ?? 0
    if (nextWidth > 0) width.value = Math.max(240, nextWidth)
  })
  resizeObserver.observe(host.value)
})

onBeforeUnmount(() => {
  resizeObserver?.disconnect()
})

const innerWidth = computed(() => Math.max(20, width.value - MARGIN.left - MARGIN.right))
const innerHeight = HEIGHT - MARGIN.top - MARGIN.bottom
const maxValue = computed(() => {
  const raw = Math.max(
    1,
    ...props.data.flatMap((point) => [point.lectura, point.matematica]),
  )
  return raw <= 4 ? 4 : Math.ceil(raw / 2) * 2
})

function xAt(index: number): number {
  const count = props.data.length
  if (count <= 1) return MARGIN.left + innerWidth.value / 2
  return MARGIN.left + (innerWidth.value * index) / (count - 1)
}

function yAt(value: number): number {
  return MARGIN.top + innerHeight * (1 - value / maxValue.value)
}

function smoothPath(points: Array<{ x: number; y: number }>): string {
  if (!points.length) return ''
  if (points.length === 1) return `M ${points[0]!.x} ${points[0]!.y}`
  let path = `M ${points[0]!.x} ${points[0]!.y}`
  for (let index = 0; index < points.length - 1; index += 1) {
    const p0 = points[index - 1] ?? points[index]!
    const p1 = points[index]!
    const p2 = points[index + 1]!
    const p3 = points[index + 2] ?? p2
    const cp1x = p1.x + (p2.x - p0.x) / 6
    const cp1y = p1.y + (p2.y - p0.y) / 6
    const cp2x = p2.x - (p3.x - p1.x) / 6
    const cp2y = p2.y - (p3.y - p1.y) / 6
    path += ` C ${cp1x} ${cp1y}, ${cp2x} ${cp2y}, ${p2.x} ${p2.y}`
  }
  return path
}

function seriesPath(key: 'lectura' | 'matematica'): string {
  return smoothPath(props.data.map((point, index) => ({ x: xAt(index), y: yAt(point[key]) })))
}

function areaPath(key: 'lectura' | 'matematica'): string {
  if (!props.data.length) return ''
  const baseline = MARGIN.top + innerHeight
  return `${seriesPath(key)} L ${xAt(props.data.length - 1)} ${baseline} L ${xAt(0)} ${baseline} Z`
}

const ticks = computed(() => {
  const total = 4
  return Array.from({ length: total + 1 }, (_, index) => {
    const ratio = index / total
    return {
      value: Math.round(maxValue.value * ratio),
      y: MARGIN.top + innerHeight * (1 - ratio),
    }
  })
})

function columnBounds(index: number): { x: number; width: number } {
  const count = props.data.length
  if (count <= 1) return { x: MARGIN.left, width: innerWidth.value }
  const leftEdge = index === 0 ? MARGIN.left : (xAt(index - 1) + xAt(index)) / 2
  const rightEdge = index === count - 1 ? MARGIN.left + innerWidth.value : (xAt(index) + xAt(index + 1)) / 2
  return { x: leftEdge, width: Math.max(1, rightEdge - leftEdge) }
}

function activePoint(index: number | null): { x: number; lectura: number; matematica: number } | null {
  if (index === null || !props.data[index]) return null
  return {
    x: xAt(index),
    lectura: yAt(props.data[index]!.lectura),
    matematica: yAt(props.data[index]!.matematica),
  }
}

const activePointPosition = computed(() => activePoint(activeIndex.value))
const activeData = computed(() => (activeIndex.value === null ? null : props.data[activeIndex.value] ?? null))
const tooltipLeft = computed(() => {
  const point = activePointPosition.value
  if (!point) return '0%'
  return `${Math.min(86, Math.max(14, (point.x / width.value) * 100))}%`
})
</script>

<template>
  <div ref="host" class="relative w-full select-none">
    <svg
      :viewBox="`0 0 ${width} ${HEIGHT}`"
      class="w-full overflow-visible"
      :style="{ height: `${HEIGHT}px` }"
      role="img"
      aria-label="Evaluaciones generadas por mes"
      @mouseleave="activeIndex = null"
    >
      <defs>
        <linearGradient :id="gradientLectura" x1="0" y1="0" x2="0" y2="1">
          <stop offset="0%" stop-color="#2dd4bf" stop-opacity="0.28" />
          <stop offset="100%" stop-color="#2dd4bf" stop-opacity="0" />
        </linearGradient>
        <linearGradient :id="gradientMatematica" x1="0" y1="0" x2="0" y2="1">
          <stop offset="0%" stop-color="#818cf8" stop-opacity="0.24" />
          <stop offset="100%" stop-color="#818cf8" stop-opacity="0" />
        </linearGradient>
      </defs>

      <!-- Rejilla horizontal -->
      <g>
        <line
          v-for="tick in ticks"
          :key="`grid-${tick.value}`"
          :x1="MARGIN.left"
          :x2="MARGIN.left + innerWidth"
          :y1="tick.y"
          :y2="tick.y"
          class="stroke-slate-200/70 dark:stroke-slate-800"
          stroke-dasharray="3 5"
          stroke-width="1"
        />
        <text
          v-for="tick in ticks"
          :key="`tick-${tick.value}`"
          :x="MARGIN.left - 8"
          :y="tick.y + 3"
          text-anchor="end"
          class="fill-slate-400 dark:fill-slate-500"
          font-size="9"
          font-weight="700"
        >{{ tick.value }}</text>
      </g>

      <!-- Áreas y series -->
      <path :d="areaPath('matematica')" :fill="`url(#${gradientMatematica})`" />
      <path :d="areaPath('lectura')" :fill="`url(#${gradientLectura})`" />
      <path :d="seriesPath('matematica')" fill="none" stroke="#818cf8" stroke-width="2.5" stroke-linecap="round" />
      <path :d="seriesPath('lectura')" fill="none" stroke="#14b8a6" stroke-width="2.5" stroke-linecap="round" />

      <!-- Etiquetas de mes -->
      <text
        v-for="(point, index) in data"
        :key="`x-${point.periodo}`"
        :x="xAt(index)"
        :y="HEIGHT - 8"
        text-anchor="middle"
        class="fill-slate-400 dark:fill-slate-500"
        font-size="10"
        font-weight="700"
      >{{ point.etiqueta }}</text>

      <!-- Indicador de hover -->
      <g v-if="activePointPosition">
        <line
          :x1="activePointPosition.x" :x2="activePointPosition.x"
          :y1="MARGIN.top" :y2="MARGIN.top + innerHeight"
          class="stroke-slate-300 dark:stroke-slate-600"
          stroke-width="1"
          stroke-dasharray="4 4"
        />
        <circle :cx="activePointPosition.x" :cy="activePointPosition.lectura" r="4.5" fill="#14b8a6" stroke-width="2" class="stroke-white dark:stroke-slate-900" />
        <circle :cx="activePointPosition.x" :cy="activePointPosition.matematica" r="4.5" fill="#818cf8" stroke-width="2" class="stroke-white dark:stroke-slate-900" />
      </g>

      <!-- Zonas de interacción -->
      <rect
        v-for="(point, index) in data"
        :key="`hover-${point.periodo}`"
        :x="columnBounds(index).x"
        :y="MARGIN.top"
        :width="columnBounds(index).width"
        :height="innerHeight"
        fill="transparent"
        class="cursor-pointer"
        @mouseenter="activeIndex = index"
        @focus="activeIndex = index"
      />
    </svg>

    <Transition
      enter-active-class="transition duration-150 ease-out"
      enter-from-class="opacity-0 translate-y-1"
      enter-to-class="opacity-100 translate-y-0"
      leave-active-class="transition duration-100 ease-in"
      leave-from-class="opacity-100"
      leave-to-class="opacity-0"
    >
      <div
        v-if="activeData && activeIndex !== null"
        class="absolute top-0 -translate-x-1/2 z-10 pointer-events-none rounded-xl border border-slate-200 dark:border-slate-700 bg-white dark:bg-slate-900 px-3 py-2 shadow-xl min-w-[128px]"
        :style="{ left: tooltipLeft }"
      >
        <p class="text-[10px] font-black uppercase tracking-widest text-slate-400 dark:text-slate-500 mb-1.5">{{ activeData.periodo }}</p>
        <div class="flex items-center justify-between gap-4 text-[11px] font-bold">
          <span class="flex items-center gap-1.5 text-slate-500 dark:text-slate-400">
            <span class="w-2 h-2 rounded-full bg-teal-400"></span> Lectura
          </span>
          <span class="text-slate-800 dark:text-white tabular-nums">{{ activeData.lectura }}</span>
        </div>
        <div class="flex items-center justify-between gap-4 text-[11px] font-bold mt-1">
          <span class="flex items-center gap-1.5 text-slate-500 dark:text-slate-400">
            <span class="w-2 h-2 rounded-full bg-indigo-400"></span> Matemática
          </span>
          <span class="text-slate-800 dark:text-white tabular-nums">{{ activeData.matematica }}</span>
        </div>
        <div class="mt-1.5 pt-1.5 border-t border-slate-100 dark:border-slate-800 flex items-center justify-between gap-4 text-[11px] font-black">
          <span class="text-slate-400 dark:text-slate-500">Total</span>
          <span class="text-slate-800 dark:text-white tabular-nums">{{ activeData.total }}</span>
        </div>
      </div>
    </Transition>
  </div>
</template>
