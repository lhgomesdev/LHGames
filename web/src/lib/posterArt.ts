/**
 * Pôster gerado para jogos sem capa. Tudo sai do título: o mesmo jogo tem sempre a mesma arte.
 */

interface Palette {
  bg: string
  a: string
  b: string
  ink: string
}

interface Shape {
  d: string
  fill?: 'a' | 'b' | 'bg'
  stroke?: 'a' | 'b'
  strokeWidth?: number
}

type Random = () => number
type Motif = (w: number, h: number, random: Random) => Shape[]

interface Typeface {
  stretch: string
  weight: number
  uppercase: boolean
  /** Largura média de um caractere, em em, para estimar as quebras de linha. */
  charWidth: number
}

const PALETTES: Palette[] = [
  { bg: '#12343b', a: '#e1b382', b: '#c86b4a', ink: '#f6ebdc' },
  { bg: '#c8421a', a: '#f7c548', b: '#3a1410', ink: '#fff6e6' },
  { bg: '#1b2a4a', a: '#f2545b', b: '#f5dfbb', ink: '#f5dfbb' },
  { bg: '#e6dac1', a: '#1f5c4d', b: '#d9772b', ink: '#18231f' },
  { bg: '#24382a', a: '#b9d18a', b: '#e9774f', ink: '#eef5dc' },
  { bg: '#efb32c', a: '#1d1a16', b: '#c9402b', ink: '#1d1a16' },
  { bg: '#0f4c5c', a: '#e36414', b: '#f6c177', ink: '#fff1de' },
  { bg: '#561a2a', a: '#e59a8f', b: '#f3d9c9', ink: '#fbe9df' },
  { bg: '#26282d', a: '#7fb7be', b: '#e8e4d9', ink: '#e8e4d9' },
  { bg: '#a3c7be', a: '#1f444b', b: '#f6f1dd', ink: '#11292d' },
  { bg: '#a83244', a: '#fcb9a0', b: '#3f101d', ink: '#ffeee6' },
  { bg: '#111a2e', a: '#fca311', b: '#5b7db1', ink: '#f2f4f8' },
  { bg: '#ee8a68', a: '#23395b', b: '#fbe3c8', ink: '#1b2740' },
  { bg: '#3f5f8a', a: '#f4d35e', b: '#12233d', ink: '#fdf6dc' },
  { bg: '#f2efe6', a: '#d63f2e', b: '#1c1c1e', ink: '#1c1c1e' },
  { bg: '#0d5c46', a: '#f3b7c0', b: '#f0e3c2', ink: '#f8ecd4' },
]

const CONDENSED: Typeface = { stretch: '62%', weight: 900, uppercase: true, charWidth: 0.5 }
const TYPEFACES: Typeface[] = [
  CONDENSED,
  { stretch: '125%', weight: 800, uppercase: false, charWidth: 0.74 },
  { stretch: '100%', weight: 750, uppercase: false, charWidth: 0.6 },
]

const circle = (x: number, y: number, r: number) =>
  `M${x - r} ${y}a${r} ${r} 0 1 0 ${r * 2} 0a${r} ${r} 0 1 0 ${-r * 2} 0Z`

const polygon = (...points: [number, number][]) =>
  `M${points.map((point) => point.join(' ')).join('L')}Z`

const rect = (x: number, y: number, w: number, h: number) => `M${x} ${y}h${w}v${h}h${-w}Z`

const sun: Motif = (w, h, random) => {
  const horizon = h * (0.62 + random() * 0.12)
  const x = w * (0.55 + random() * 0.2)
  const radius = Math.min(w, h) * 0.34
  const reflections = [0, 1, 2, 3].map((i) => {
    const half = radius * (1 - i * 0.2)
    return rect(x - half, horizon + h * (0.05 + i * 0.075), half * 2, h * 0.025)
  })
  return [
    { d: circle(x, horizon - radius * 0.35, radius), fill: 'a' },
    { d: rect(0, horizon, w, h), fill: 'b' },
    { d: reflections.join(''), fill: 'a' },
  ]
}

const arcs: Motif = (w, h, random) => {
  const x = random() > 0.5 ? w : w * 0.5
  const step = Math.min(w, h) * 0.13
  return [1, 2, 3, 4, 5, 6].map((ring) => ({
    d: circle(x, h, step * ring),
    stroke: ring % 2 ? 'a' : 'b',
    strokeWidth: step * 0.55,
  }))
}

const stripes: Motif = (w, h, random) => {
  const band = Math.min(w, h) * (0.12 + random() * 0.06)
  const start = w * (0.35 + random() * 0.25)
  return [0, 1, 2, 3].map((i) => {
    const x = start + i * band * 1.55
    return {
      d: polygon([x, 0], [x + band, 0], [x + band - h * 0.6, h], [x - h * 0.6, h]),
      fill: i % 2 ? 'b' : 'a',
    }
  })
}

const peaks: Motif = (w, h, random) => {
  const unit = Math.min(w, h)
  const peak = (x: number, height: number, half: number) =>
    polygon([x - half, h], [x, h - height], [x + half, h])
  const main = w * (0.5 + random() * 0.2)
  return [
    { d: circle(w * (0.76 + random() * 0.1), h * 0.2, unit * 0.12), fill: 'b' },
    { d: peak(main - unit * 0.45, h * 0.5, unit * 0.55), fill: 'b' },
    { d: peak(main + unit * 0.1, h * 0.78, unit * 0.62), fill: 'a' },
    { d: peak(main + unit * 0.55, h * 0.42, unit * 0.4), fill: 'bg' },
  ]
}

const dots: Motif = (w, h, random) => {
  const columns = Math.round(w / (Math.min(w, h) / 6))
  const cell = w / columns
  const rows = Math.ceil(h / cell)
  const focusX = columns * (0.5 + random() * 0.4)
  const focusY = rows * random()
  const groups: Record<'a' | 'b', string[]> = { a: [], b: [] }
  for (let row = 0; row < rows; row++) {
    for (let column = 0; column < columns; column++) {
      const distance = Math.hypot(column + 0.5 - focusX, row + 0.5 - focusY)
      const radius = cell * Math.max(0.07, 0.47 - distance * 0.07)
      groups[distance < 2 ? 'b' : 'a'].push(
        circle((column + 0.5) * cell, (row + 0.5) * cell, radius),
      )
    }
  }
  return [
    { d: groups.a.join(''), fill: 'a' },
    { d: groups.b.join(''), fill: 'b' },
  ]
}

const tiles: Motif = (w, h, random) => {
  const columns = Math.max(3, Math.round(w / (Math.min(w, h) / 3)))
  const cell = w / columns
  const groups: Record<'a' | 'b', string[]> = { a: [], b: [] }
  for (let y = 0; y < h; y += cell) {
    for (let column = 0; column < columns; column++) {
      const x = column * cell
      const pieces = [
        `M${x} ${y}h${cell}a${cell} ${cell} 0 0 1 ${-cell} ${cell}Z`,
        `M${x + cell} ${y}v${cell}a${cell} ${cell} 0 0 1 ${-cell} ${-cell}Z`,
        `M${x + cell} ${y + cell}h${-cell}a${cell} ${cell} 0 0 1 ${cell} ${-cell}Z`,
        `M${x} ${y + cell}v${-cell}a${cell} ${cell} 0 0 1 ${cell} ${cell}Z`,
        circle(x + cell / 2, y + cell / 2, cell * 0.3),
      ]
      groups[random() > 0.4 ? 'a' : 'b'].push(pick(pieces, random))
    }
  }
  return [
    { d: groups.a.join(''), fill: 'a' },
    { d: groups.b.join(''), fill: 'b' },
  ]
}

const waves: Motif = (w, h, random) => {
  const length = Math.min(w, h) * (0.5 + random() * 0.25)
  const wave = (y: number, shift: number) => {
    let d = `M${-shift} ${y}q${length / 4} ${-h * 0.14} ${length / 2} 0`
    for (let x = length / 2 - shift; x < w; x += length / 2) d += `t${length / 2} 0`
    return `${d}V${h}H${-shift}Z`
  }
  return (['a', 'bg', 'b', 'bg', 'a'] as const).map((fill, i) => ({
    d: wave(h * (0.32 + i * 0.145), length * (i % 2 ? 0.5 : 0) + length * 0.1 * i),
    fill,
  }))
}

const rays: Motif = (w, h, random) => {
  const x = w * (0.5 + random() * 0.25)
  const y = h * (0.45 + random() * 0.3)
  const reach = w + h
  const count = 11
  const beams = Array.from({ length: count }, (_, i) => {
    const angle = (i / count) * Math.PI * 2
    const spread = Math.PI / count / 2
    return polygon(
      [x, y],
      [x + Math.cos(angle - spread) * reach, y + Math.sin(angle - spread) * reach],
      [x + Math.cos(angle + spread) * reach, y + Math.sin(angle + spread) * reach],
    )
  })
  return [
    { d: beams.join(''), fill: 'a' },
    { d: circle(x, y, Math.min(w, h) * 0.24), fill: 'b' },
  ]
}

const steps: Motif = (w, h, random) => {
  const count = Math.round(w / (Math.min(w, h) / 6))
  const size = w / count
  const back: string[] = []
  const front: string[] = []
  for (let i = 0; i < count; i++) {
    const top = h - size * (1 + Math.floor((i / count) * 3 + random() * 2.2))
    back.push(rect(i * size, top - size, size, h))
    front.push(rect(i * size, top + size * 0.5, size, h))
  }
  return [
    { d: back.join(''), fill: 'b' },
    { d: front.join(''), fill: 'a' },
  ]
}

const MOTIFS = [sun, arcs, stripes, peaks, dots, tiles, waves, rays, steps]

function createRandom(text: string): Random {
  let seed = 2166136261
  for (const char of text) seed = Math.imul(seed ^ char.codePointAt(0)!, 16777619)
  return () => {
    seed = (seed + 0x6d2b79f5) | 0
    let t = Math.imul(seed ^ (seed >>> 15), 1 | seed)
    t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296
  }
}

const pick = <T>(items: T[], random: Random) => items[Math.floor(random() * items.length)]!

function countLines(words: string[], charsPerLine: number): number {
  let lines = 1
  let used = 0
  for (const word of words) {
    if (used > 0 && used + 1 + word.length > charsPerLine) {
      lines++
      used = word.length
    } else {
      used += (used > 0 ? 1 : 0) + word.length
    }
  }
  return lines
}

// Medidas em cqw (1% da largura do pôster). A faixa do título ocupa 44% de um pôster 3:4.
const TITLE_WIDTH = 84
const TITLE_HEIGHT = 46
const MIN_TITLE_SIZE = 7

/** Maior corpo em que o título cabe na faixa sem quebrar palavra. */
function fitTitle(title: string, typeface: Typeface): number {
  const words = title.split(/\s+/)
  const longest = Math.max(...words.map((word) => word.length))
  for (let size = 25; size > MIN_TITLE_SIZE; size -= 0.5) {
    const charsPerLine = Math.floor(TITLE_WIDTH / (size * typeface.charWidth))
    if (longest <= charsPerLine && countLines(words, charsPerLine) * size <= TITLE_HEIGHT) {
      return size
    }
  }
  return MIN_TITLE_SIZE
}

export function createPoster(title: string) {
  const random = createRandom(title)
  const palette = pick(PALETTES, random)
  const motif = pick(MOTIFS, random)
  const titleOnTop = random() > 0.6
  let typeface = pick(TYPEFACES, random)
  let titleSize = fitTitle(title, typeface)
  // Título comprido em letra larga fica miúdo: a condensada resolve.
  if (titleSize < 13) {
    typeface = CONDENSED
    titleSize = fitTitle(title, typeface)
  }

  return {
    palette,
    titleOnTop,
    typeface,
    titleSize,
    // Sequência própria, para a versão larga e a vertical partirem do mesmo sorteio.
    draw: (width: number, height: number) => motif(width, height, createRandom(`${title}:arte`)),
  }
}
