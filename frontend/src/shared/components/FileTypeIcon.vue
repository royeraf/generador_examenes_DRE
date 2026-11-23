<script setup lang="ts">
import { computed } from 'vue'
import { esImagenArchivo, iconoArchivo } from '../utils/fileIcons'

/**
 * Icono de un archivo según su extensión.
 *
 * Usa los logos reales (Word, Excel, PowerPoint, PDF, imagen y genérico) en
 * lugar de íconos de línea: el formato del archivo se reconoce de inmediato,
 * igual que en los exploradores de archivos del sistema.
 *
 * Si se pasa `url` y el archivo es una imagen, se muestra la miniatura real.
 */
const props = withDefaults(defineProps<{
  /** Nombre o ruta del archivo; de ahí se deduce la extensión. */
  filename?: string
  /** Extensión explícita (con o sin punto); tiene prioridad sobre `filename`. */
  extension?: string
  /** URL de la miniatura. Solo se usa cuando el archivo es una imagen. */
  url?: string
  /** Texto alternativo. Vacío por defecto: en botones el ícono es decorativo. */
  alt?: string
  size?: 'xs' | 'sm' | 'md' | 'lg'
}>(), {
  filename: '',
  extension: '',
  url: '',
  alt: '',
  size: 'sm',
})

const nombre = computed(() =>
  props.extension ? `archivo.${props.extension.replace(/^\./, '')}` : props.filename,
)

const esMiniatura = computed(() => !!props.url && esImagenArchivo(nombre.value))
const src = computed(() => (esMiniatura.value ? props.url : iconoArchivo(nombre.value)))

const SIZE_CLASSES: Record<NonNullable<typeof props.size>, string> = {
  xs: 'w-4 h-4',
  sm: 'w-5 h-5',
  md: 'w-7 h-7',
  lg: 'w-9 h-9',
}
</script>

<template>
  <img
    :src="src"
    :alt="alt"
    loading="lazy"
    draggable="false"
    class="shrink-0 select-none"
    :class="[SIZE_CLASSES[size], esMiniatura ? 'rounded-md object-cover' : 'object-contain']"
  />
</template>
