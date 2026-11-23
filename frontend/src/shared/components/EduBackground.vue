<script setup lang="ts">
import { computed, useId } from 'vue'
import type { Component } from 'vue'
import {
  Atom, Award, Binary, BookMarked, BookOpen, Brain, Calculator, Calendar,
  Clock, Compass, Dna, FileText, FlaskConical, Globe, GraduationCap, Hash,
  Languages, Leaf, Library, Lightbulb, Map as MapIcon, Microscope, Music,
  NotebookPen, Palette, PenTool, Percent, Pencil, Pi, Puzzle, Rocket, Ruler,
  Scale, Scroll, Shapes, Sigma, Sparkles, Star, Target, Telescope, Trophy,
  Variable,
} from 'lucide-vue-next'

// `variant` se conserva por compatibilidad con las vistas que ya lo pasan.
const props = defineProps<{ variant?: string }>()

const FALLBACK_TINT = 'text-teal-700/10 dark:text-teal-300/15'

// Tintes muy suaves por módulo: el patrón acompaña, nunca compite con el contenido.
const TINTS: Record<string, string> = {
  teal: FALLBACK_TINT,
  indigo: 'text-indigo-700/10 dark:text-indigo-300/15',
  violet: 'text-violet-700/10 dark:text-violet-300/15',
  emerald: 'text-emerald-700/10 dark:text-emerald-300/15',
}

const tintClass = computed(() => (props.variant ? TINTS[props.variant] : undefined) ?? FALLBACK_TINT)

const patternId = `edu-doodle-${useId().replace(/[^a-zA-Z0-9_-]/g, '')}`

interface Doodle {
  icon: Component
  x: number
  y: number
  size: number
  rotate: number
}

/**
 * Baldosa de 560×560 con iconos escolares dispersos, al estilo del fondo de
 * WhatsApp/Telegram: repetición irregular, trazo fino y rotaciones leves.
 */
const DOODLES: Doodle[] = [
  { icon: BookOpen, x: 182.9, y: 347.2, size: 25, rotate: 8 },
  { icon: Pencil, x: 377.6, y: 138.4, size: 25, rotate: 2 },
  { icon: GraduationCap, x: 274.6, y: 271.6, size: 29, rotate: 5 },
  { icon: Calculator, x: 448.5, y: 376.1, size: 23, rotate: 7 },
  { icon: Globe, x: 353.8, y: 288.5, size: 29, rotate: -10 },
  { icon: Atom, x: 201.9, y: 282.1, size: 23, rotate: 12 },
  { icon: Ruler, x: 54.2, y: 435.1, size: 29, rotate: 10 },
  { icon: FlaskConical, x: 331.7, y: 385.2, size: 27, rotate: -14 },
  { icon: Lightbulb, x: 393, y: 228.1, size: 20, rotate: 8 },
  { icon: Sigma, x: 130.9, y: 53.3, size: 24, rotate: -7 },
  { icon: Pi, x: 383, y: 473.2, size: 24, rotate: 8 },
  { icon: Compass, x: 179.7, y: 438.5, size: 25, rotate: 6 },
  { icon: NotebookPen, x: 243.1, y: 60.4, size: 26, rotate: 6 },
  { icon: Brain, x: 250.6, y: 425.2, size: 30, rotate: 4 },
  { icon: Palette, x: 450.5, y: 448.4, size: 27, rotate: -15 },
  { icon: Scroll, x: 465.4, y: 69.6, size: 23, rotate: 11 },
  { icon: Microscope, x: 38.6, y: 54.2, size: 21, rotate: 3 },
  { icon: Trophy, x: 130.8, y: 193.3, size: 30, rotate: 11 },
  { icon: Star, x: 499.4, y: 190.5, size: 25, rotate: -2 },
  { icon: Sparkles, x: 309.4, y: 464.8, size: 24, rotate: -2 },
  { icon: Binary, x: 219.5, y: 133, size: 27, rotate: 13 },
  { icon: Dna, x: 460.3, y: 290.3, size: 29, rotate: 10 },
  { icon: Puzzle, x: 62, y: 503.7, size: 30, rotate: 8 },
  { icon: Target, x: 60.8, y: 289.6, size: 27, rotate: 12 },
  { icon: Award, x: 510.3, y: 514, size: 20, rotate: -6 },
  { icon: BookMarked, x: 323.8, y: 86.4, size: 22, rotate: 9 },
  { icon: Library, x: 96.7, y: 130.7, size: 26, rotate: 3 },
  { icon: PenTool, x: 300.4, y: 155.9, size: 22, rotate: -9 },
  { icon: Music, x: 235.3, y: 209.3, size: 26, rotate: -1 },
  { icon: Shapes, x: 508, y: 350.7, size: 29, rotate: 1 },
  { icon: Percent, x: 47, y: 224.5, size: 22, rotate: 7 },
  { icon: Hash, x: 506.3, y: 120.6, size: 30, rotate: 9 },
  { icon: Variable, x: 201.6, y: 500.3, size: 24, rotate: 10 },
  { icon: MapIcon, x: 18.1, y: 375, size: 25, rotate: 15 },
  { icon: Clock, x: 24.8, y: 126.9, size: 28, rotate: 7 },
  { icon: Calendar, x: 251, y: 350.9, size: 30, rotate: -3 },
  { icon: FileText, x: 122.8, y: 390.1, size: 22, rotate: -3 },
  { icon: Languages, x: 125.3, y: 269.1, size: 28, rotate: -6 },
  { icon: Rocket, x: 402.6, y: 67.5, size: 20, rotate: 7 },
  { icon: Telescope, x: 328.5, y: 18.7, size: 25, rotate: -14 },
  { icon: Leaf, x: 322.9, y: 213.8, size: 28, rotate: -6 },
  { icon: Scale, x: 443.9, y: 153.6, size: 27, rotate: 2 },
]

// Pequeños detalles de papelería para romper la retícula.
const MARKS = [
  { x: 161.7, y: 98.8, r: 1.2 },
  { x: 380.3, y: 288.0, r: 1.7 },
  { x: 320.1, y: 464.6, r: 1.6 },
  { x: 407.4, y: 280.6, r: 1.7 },
  { x: 523.0, y: 122.8, r: 1.8 },
  { x: 265.8, y: 300.3, r: 1.2 },
  { x: 188.0, y: 229.1, r: 1.2 },
  { x: 166.0, y: 167.6, r: 1.8 },
  { x: 437.9, y: 29.7, r: 1.5 },
  { x: 395.9, y: 332.0, r: 1.7 },
  { x: 240.1, y: 119.4, r: 1.2 },
  { x: 362.2, y: 85.8, r: 1.8 },
  { x: 402.9, y: 80.0, r: 1.5 },
  { x: 136.1, y: 273.5, r: 1.3 },
  { x: 289.2, y: 320.8, r: 1.7 },
  { x: 397.3, y: 377.9, r: 1.5 },
  { x: 188.8, y: 210.6, r: 1.3 },
  { x: 242.0, y: 197.9, r: 1.3 },
  { x: 119.0, y: 309.0, r: 1.5 },
  { x: 411.3, y: 320.5, r: 1.7 },
  { x: 317.0, y: 161.9, r: 1.5 },
  { x: 521.3, y: 240.0, r: 1.5 },
]
</script>

<template>
  <div class="fixed inset-0 overflow-hidden pointer-events-none z-0" aria-hidden="true">
    <svg class="h-full w-full" :class="tintClass" xmlns="http://www.w3.org/2000/svg">
      <defs>
        <pattern :id="patternId" width="560" height="560" patternUnits="userSpaceOnUse">
          <g fill="none" stroke="currentColor" stroke-linecap="round" stroke-linejoin="round">
            <component
              v-for="(doodle, i) in DOODLES"
              :is="doodle.icon"
              :key="`icon-${i}`"
              :size="doodle.size"
              :x="doodle.x"
              :y="doodle.y"
              :stroke-width="1.5"
              :transform="`rotate(${doodle.rotate} ${doodle.x + doodle.size / 2} ${doodle.y + doodle.size / 2})`"
            />
            <circle
              v-for="(mark, i) in MARKS"
              :key="`mark-${i}`"
              :cx="mark.x"
              :cy="mark.y"
              :r="mark.r"
              fill="currentColor"
              stroke="none"
            />
          </g>
        </pattern>
      </defs>
      <rect width="100%" height="100%" :fill="`url(#${patternId})`" />
    </svg>
  </div>
</template>
