/**
 * Iconos de archivos según su extensión.
 *
 * Los SVG viven en `public/icons/archivos/` y se sirven desde la raíz del sitio
 * (`/icons/archivos/…`). Son los logos oficiales de Word, Excel, PowerPoint y
 * PDF (estilo Microsoft Office 2025 / Adobe Acrobat), más un icono de imagen y
 * un tipo genérico para cualquier otra extensión.
 *
 * Se usan como imágenes reales en lugar de íconos de línea: se reconocen de
 * inmediato y dan contexto sobre el formato que se descarga o se adjunta.
 */

/** Extensiones que se consideran imagen (se previsualizan con su miniatura). */
export const IMAGENES = ['png', 'jpg', 'jpeg', 'gif', 'webp', 'bmp', 'svg', 'avif'] as const

const BASE = '/icons/archivos'

/**
 * Ruta del SVG por extensión. Varias extensiones comparten icono: por ejemplo
 * `doc` y `docx` son ambos de Word.
 */
const ICONOS: Record<string, string> = {
  // PDF
  pdf: `${BASE}/pdf.svg`,

  // Word
  doc: `${BASE}/word.svg`,
  docx: `${BASE}/word.svg`,
  rtf: `${BASE}/word.svg`,
  odt: `${BASE}/word.svg`,

  // Excel
  xls: `${BASE}/excel.svg`,
  xlsx: `${BASE}/excel.svg`,
  xlsm: `${BASE}/excel.svg`,
  xlsb: `${BASE}/excel.svg`,
  xlm: `${BASE}/excel.svg`,
  csv: `${BASE}/excel.svg`,
  ods: `${BASE}/excel.svg`,

  // PowerPoint
  ppt: `${BASE}/powerpoint.svg`,
  pptx: `${BASE}/powerpoint.svg`,
  pptm: `${BASE}/powerpoint.svg`,
  odp: `${BASE}/powerpoint.svg`,

  // Imagen
  png: `${BASE}/image.svg`,
  jpg: `${BASE}/image.svg`,
  jpeg: `${BASE}/image.svg`,
  gif: `${BASE}/image.svg`,
  webp: `${BASE}/image.svg`,
  bmp: `${BASE}/image.svg`,
  svg: `${BASE}/image.svg`,
  avif: `${BASE}/image.svg`,
}

/** Icono genérico: cualquier extensión no contemplada o sin extensión. */
export const ICONO_GENERICO = `${BASE}/file.svg`

/** Extensión en minúsculas de un nombre o URL (sin query string ni hash). */
export function extensionDe(nombre: string): string {
  const limpio = String(nombre ?? '').split(/[?#]/)[0] ?? ''
  const ultimo = limpio.split(/[\\/]/).pop() ?? ''
  const partes = ultimo.split('.')
  return partes.length > 1 ? (partes.pop() ?? '').toLowerCase() : ''
}

/** ¿El archivo es una imagen previsualizable como miniatura? */
export function esImagenArchivo(nombre: string): boolean {
  return (IMAGENES as readonly string[]).includes(extensionDe(nombre))
}

/** Ruta del icono que corresponde a la extensión del archivo. */
export function iconoArchivo(nombre: string): string {
  return ICONOS[extensionDe(nombre)] ?? ICONO_GENERICO
}

/** ¿La extensión del archivo tiene un icono propio? */
export function tieneIconoPropio(nombre: string): boolean {
  return extensionDe(nombre) in ICONOS
}
