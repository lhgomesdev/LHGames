import { describe, expect, it } from 'vitest'
import type { Game, Purchase } from '@/api/types'
import { parseMoney } from '@/lib/money'
import { boughtIn, costByGame, groupSpending, lastMonths, valueByGame } from '@/lib/spending'

const purchase = (data: Partial<Purchase>): Purchase => ({
  id: 'p',
  title: 'Hades',
  amount_cents: 1000,
  kind: 'game',
  game_id: 'g1',
  platform: null,
  store: null,
  purchased_on: null,
  note: '',
  created_at: '',
  updated_at: '',
  ...data,
})

describe('parseMoney', () => {
  it.each([
    ['59,90', 5990],
    ['59.90', 5990],
    ['1.234', 123400],
    ['1.234,56', 123456],
    ['R$ 60', 6000],
    ['0', 0],
    ['1.000.000', 100_000_000],
  ])('lê %s', (text, cents) => expect(parseMoney(text)).toBe(cents))

  it.each(['', 'abc', '-5', '1,234', '1.000.000,01'])('recusa "%s"', (text) =>
    expect(parseMoney(text)).toBeNull(),
  )
})

describe('gastos', () => {
  it('lastMonths atravessa a virada do ano', () => {
    expect(lastMonths('2027-02-10', 4)).toEqual(['2026-11', '2026-12', '2027-01', '2027-02'])
  })

  it('compra sem data não entra em período nenhum', () => {
    expect(boughtIn([purchase({}), purchase({ purchased_on: '2026-12-01' })], '2026')).toHaveLength(1)
  })

  it('agrupa sem diferenciar maiúsculas e esconde o que foi de graça', () => {
    const items = [
      purchase({ store: 'Steam' }),
      purchase({ store: 'steam', amount_cents: 500 }),
      purchase({ store: 'Epic', amount_cents: 0 }),
    ]
    expect(groupSpending(items, ({ store }) => store ?? '')).toEqual([{ label: 'Steam', cents: 1500 }])
  })

  it('soma extras ao custo do jogo, mas não assinaturas', () => {
    const items = [
      purchase({}),
      purchase({ kind: 'dlc', amount_cents: 500 }),
      purchase({ kind: 'subscription', game_id: null, title: 'Game Pass' }),
    ]
    expect(costByGame(items).map(({ cents }) => cents)).toEqual([1500])
  })

  it('custo por hora ignora quem mal foi jogado ou só tem DLC', () => {
    const games = [
      { id: 'g1', hours_played: 10 },
      { id: 'g2', hours_played: 1 },
      { id: 'g3', hours_played: 10 },
    ] as Game[]
    const items = [purchase({}), purchase({ game_id: 'g2' }), purchase({ game_id: 'g3', kind: 'dlc' })]
    expect(valueByGame(items, games).map(({ key, centsPerHour }) => [key, centsPerHour])).toEqual([['g1', 100]])
  })
})
