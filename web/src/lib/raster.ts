import { CHAR_WIDTH } from './ascii'
import { createPoster } from './posterArt'

export interface Size {
  width: number
  height: number
}

export const rowsFor = ({ width, height }: Size, columns: number) =>
  Math.round((columns * CHAR_WIDTH * height) / width)

/** Um pixel por caractere. */
function createCanvas(columns: number, rows: number) {
  const canvas = document.createElement('canvas')
  canvas.width = columns
  canvas.height = rows
  return canvas.getContext('2d', { willReadFrequently: true })!
}

/** Desenho gerado a partir do título, para jogos sem imagem. */
export function rasterizeTitle(title: string, size: Size, columns: number): Uint8ClampedArray {
  const rows = rowsFor(size, columns)
  const context = createCanvas(columns, rows)
  const { palette: colors, draw } = createPoster(title)
  // Fundo preto vira espaço vazio, e só o desenho ganha caracteres.
  const palette = { ...colors, bg: '#000' }
  context.fillStyle = palette.bg
  context.fillRect(0, 0, columns, rows)
  context.scale(columns / size.width, rows / size.height)
  for (const { d, fill, stroke, strokeWidth } of draw(size.width, size.height)) {
    const path = new Path2D(d)
    if (fill) {
      context.fillStyle = palette[fill]
      context.fill(path)
    }
    if (stroke) {
      context.strokeStyle = palette[stroke]
      context.lineWidth = strokeWidth ?? 1
      context.stroke(path)
    }
  }
  return context.getImageData(0, 0, columns, rows).data
}

/** Falha se a imagem não carregar ou se o servidor dela não permitir a leitura (CORS). */
export async function rasterizeImage(
  src: string,
  size: Size,
  columns: number,
): Promise<Uint8ClampedArray> {
  const image = new Image()
  image.crossOrigin = 'anonymous'
  image.src = src
  await image.decode()

  const rows = rowsFor(size, columns)
  const context = createCanvas(columns, rows)
  context.imageSmoothingQuality = 'high'
  // Corta como `object-fit: cover`.
  const scale = Math.max(size.width / image.naturalWidth, size.height / image.naturalHeight)
  const width = size.width / scale
  const height = size.height / scale
  const x = (image.naturalWidth - width) / 2
  const y = (image.naturalHeight - height) / 2
  context.drawImage(image, x, y, width, height, 0, 0, columns, rows)
  return context.getImageData(0, 0, columns, rows).data
}
