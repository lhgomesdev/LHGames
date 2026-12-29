import { describe, expect, it } from 'vitest'
import { contrastWithBackground, FALLBACK_ACCENT, pickAccent, toAscii } from '@/lib/ascii'

const pixels = (...colors: [number, number, number][]) =>
  new Uint8ClampedArray(colors.flatMap((color) => [...color, 255]))

const toRgb = (hex: string) =>
  [1, 3, 5].map((at) => parseInt(hex.slice(at, at + 2), 16)) as [number, number, number]

describe('toAscii', () => {
  it('quebra em linhas e vai do vazio ao mais denso conforme o brilho', () => {
    const art = toAscii(pixels([0, 0, 0], [255, 255, 255], [255, 255, 255], [0, 0, 0]), 2)
    expect(art).toBe(' @\n@ ')
  })

  it('estica o contraste de uma arte escura e aguenta uma cor só', () => {
    expect(toAscii(pixels([5, 5, 5], [30, 30, 30]), 2)).toBe(' @')
    expect(toAscii(pixels([80, 80, 80], [80, 80, 80]), 2)).toBe('  ')
  })
})

describe('pickAccent', () => {
  it('escolhe a cor viva que mais aparece, não o cinza do fundo', () => {
    const grays = Array.from({ length: 20 }, () => [90, 90, 90] as [number, number, number])
    const [r, g, b] = toRgb(pickAccent(pixels(...grays, [200, 160, 20], [200, 160, 20], [20, 60, 200])))
    expect(r).toBeGreaterThan(g)
    expect(g).toBeGreaterThan(b)
  })

  it('clareia cores escuras até darem leitura', () => {
    for (const color of [[20, 20, 120], [90, 0, 0], [60, 0, 90]] as [number, number, number][]) {
      expect(contrastWithBackground(toRgb(pickAccent(pixels(color))))).toBeGreaterThanOrEqual(6.9)
    }
  })

  it('acha a cor de um desenho pequeno em fundo preto', () => {
    const black = Array.from({ length: 200 }, () => [0, 0, 0] as [number, number, number])
    expect(pickAccent(pixels(...black, [200, 60, 40]))).not.toBe(FALLBACK_ACCENT)
  })

  it('usa branco quando a arte não tem cor', () => {
    expect(pickAccent(pixels([10, 10, 10], [200, 200, 200]))).toBe(FALLBACK_ACCENT)
  })
})
