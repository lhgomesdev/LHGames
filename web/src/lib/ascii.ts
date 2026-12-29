/** Imagem em caracteres e cor de destaque, a partir dos pixels (RGBA) de uma arte já reduzida. */

/** Do vazio ao mais denso: no fundo escuro, mais tinta é mais luz. */
const RAMP = ' .:-=+*#%@'

/** Largura de um caractere da JetBrains Mono, em em. Com `line-height: 1`, é a proporção da célula. */
export const CHAR_WIDTH = 0.6

export const FALLBACK_ACCENT = '#f2f2f2'
const BACKGROUND = [11, 11, 11] as const
/** Folga acima dos 4,5:1 do texto: as bordas usam o destaque misturado ao fundo. */
const MIN_CONTRAST = 7
const HUE_BINS = 24
const MIN_SATURATION = 0.25
const MIN_COLOR_SHARE = 0.04

type Rgb = readonly [number, number, number]

const luma = (r: number, g: number, b: number) => 0.299 * r + 0.587 * g + 0.114 * b

export function toAscii(pixels: Uint8ClampedArray, columns: number): string {
  const values: number[] = []
  for (let i = 0; i < pixels.length; i += 4) {
    values.push(luma(pixels[i]!, pixels[i + 1]!, pixels[i + 2]!))
  }
  const min = Math.min(...values)
  // Estica o contraste, para uma arte escura também aparecer.
  const range = Math.max(...values) - min || 1
  const chars = values.map((value) => RAMP[Math.round(((value - min) / range) * (RAMP.length - 1))])
  const lines: string[] = []
  for (let i = 0; i < chars.length; i += columns) lines.push(chars.slice(i, i + columns).join(''))
  return lines.join('\n')
}

function relativeLuminance(color: Rgb): number {
  const [r, g, b] = color.map((channel) => {
    const value = channel / 255
    return value <= 0.04045 ? value / 12.92 : ((value + 0.055) / 1.055) ** 2.4
  }) as [number, number, number]
  return 0.2126 * r + 0.7152 * g + 0.0722 * b
}

export const contrastWithBackground = (color: Rgb) =>
  (relativeLuminance(color) + 0.05) / (relativeLuminance(BACKGROUND) + 0.05)

function hueOf(r: number, g: number, b: number): number {
  const max = Math.max(r, g, b)
  const delta = max - Math.min(r, g, b)
  if (max === r) return (((g - b) / delta + 6) % 6) / 6
  if (max === g) return ((b - r) / delta + 2) / 6
  return ((r - g) / delta + 4) / 6
}

const toHex = (color: Rgb) =>
  `#${color.map((channel) => Math.round(channel).toString(16).padStart(2, '0')).join('')}`

/** A cor viva que mais aparece, clareada até dar leitura no fundo. Arte sem cor vira branco. */
export function pickAccent(pixels: Uint8ClampedArray): string {
  const bins = Array.from({ length: HUE_BINS }, () => ({ weight: 0, r: 0, g: 0, b: 0 }))
  let colored = 0
  let light = 0
  for (let i = 0; i < pixels.length; i += 4) {
    const [r, g, b] = [pixels[i]!, pixels[i + 1]!, pixels[i + 2]!]
    const max = Math.max(r, g, b)
    light += max / 255
    const saturation = max ? (max - Math.min(r, g, b)) / max : 0
    if (saturation < MIN_SATURATION) continue
    const weight = saturation * (max / 255)
    const bin = bins[Math.floor(hueOf(r, g, b) * HUE_BINS) % HUE_BINS]!
    bin.weight += weight
    bin.r += r * weight
    bin.g += g * weight
    bin.b += b * weight
    colored += weight
  }
  // Compara com a luz da arte, não com a área: um fundo preto não a torna sem cor.
  if (colored <= light * MIN_COLOR_SHARE) return FALLBACK_ACCENT

  const sum = bins.reduce((best, bin) => (bin.weight > best.weight ? bin : best))
  // Leva o canal mais forte a 255 antes de clarear: mantém o matiz e a cor fica viva.
  const scale = 255 / Math.max(sum.r, sum.g, sum.b)
  const vivid: Rgb = [sum.r * scale, sum.g * scale, sum.b * scale]
  for (let white = 0; white < 1; white += 0.05) {
    const color = vivid.map((channel) => channel + (255 - channel) * white) as unknown as Rgb
    if (contrastWithBackground(color) >= MIN_CONTRAST) return toHex(color)
  }
  return FALLBACK_ACCENT
}
