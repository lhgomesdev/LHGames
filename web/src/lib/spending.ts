import type { Game, Purchase, PurchaseKind } from '@/api/types'
import { normalize } from './format'

export const KINDS: { value: PurchaseKind; label: string }[] = [
  { value: 'game', label: 'Jogo' },
  { value: 'dlc', label: 'DLC' },
  { value: 'microtransaction', label: 'Compra dentro do jogo' },
  { value: 'subscription', label: 'Assinatura' },
  { value: 'other', label: 'Outro' },
]

/** Tipos que pertencem a um jogo da biblioteca. */
export const GAME_KINDS: PurchaseKind[] = ['game', 'dlc', 'microtransaction']

export const kindLabel = (kind: PurchaseKind) =>
  KINDS.find(({ value }) => value === kind)?.label ?? kind

/** Abaixo disto o custo por hora só diz que o jogo quase não foi aberto. */
export const MIN_HOURS_FOR_VALUE = 2

export const sumCents = (purchases: Purchase[]) =>
  purchases.reduce((total, { amount_cents }) => total + amount_cents, 0)

/** `period` é "AAAA" ou "AAAA-MM". Compras sem data nunca entram. */
export const boughtIn = (purchases: Purchase[], period: string) =>
  purchases.filter(({ purchased_on }) => purchased_on?.startsWith(period))

/** Da mais recente para a mais antiga; sem data no fim. */
export const byDate = (a: Purchase, b: Purchase) =>
  (b.purchased_on ?? '').localeCompare(a.purchased_on ?? '') ||
  b.created_at.localeCompare(a.created_at)

export function lastMonths(today: string, count: number): string[] {
  const [year = 0, month = 0] = today.split('-').map(Number)
  return Array.from({ length: count }, (_, index) => {
    const date = new Date(year, month - count + index, 1)
    return `${date.getFullYear()}-${String(date.getMonth() + 1).padStart(2, '0')}`
  })
}

export const monthsOfYear = (year: string) =>
  Array.from({ length: 12 }, (_, index) => `${year}-${String(index + 1).padStart(2, '0')}`)

export interface SpendingGroup {
  label: string
  cents: number
}

/** Soma por rótulo, sem separar "steam" de "Steam", do maior para o menor gasto. */
export function groupSpending(
  purchases: Purchase[],
  labelOf: (purchase: Purchase) => string,
): SpendingGroup[] {
  const groups = new Map<string, SpendingGroup>()
  for (const purchase of purchases) {
    const label = labelOf(purchase)
    const group = groups.get(normalize(label)) ?? { label, cents: 0 }
    group.cents += purchase.amount_cents
    groups.set(normalize(label), group)
  }
  return [...groups.values()].filter(({ cents }) => cents > 0).sort((a, b) => b.cents - a.cents)
}

export interface GameCost {
  key: string
  title: string
  gameId: string | null
  cents: number
}

/** Quanto cada jogo custou somando os extras, do mais caro para o mais barato. */
export function costByGame(purchases: Purchase[]): GameCost[] {
  const costs = new Map<string, GameCost>()
  for (const { kind, game_id, title, amount_cents } of purchases) {
    if (!GAME_KINDS.includes(kind)) continue
    const key = game_id ?? normalize(title)
    const cost = costs.get(key) ?? { key, title, gameId: game_id, cents: 0 }
    cost.cents += amount_cents
    costs.set(key, cost)
  }
  return [...costs.values()].filter(({ cents }) => cents > 0).sort((a, b) => b.cents - a.cents)
}

export interface GameValue extends GameCost {
  hours: number
  centsPerHour: number
}

/**
 * Custo por hora dos jogos, do menor para o maior. Ficam de fora os de graça, os jogados por
 * menos de `MIN_HOURS_FOR_VALUE` horas e os que só têm extras, cujo preço ainda não se sabe.
 */
export function valueByGame(purchases: Purchase[], games: Game[]): GameValue[] {
  const hoursById = new Map(games.map((game) => [game.id, game.hours_played]))
  const priced = pricedGameIds(purchases)
  return costByGame(purchases)
    .flatMap((cost) => {
      const hours = (cost.gameId && hoursById.get(cost.gameId)) || 0
      if (hours < MIN_HOURS_FOR_VALUE || !cost.gameId || !priced.has(cost.gameId)) return []
      return { ...cost, hours, centsPerHour: cost.cents / hours }
    })
    .sort((a, b) => a.centsPerHour - b.centsPerHour)
}

/** Jogos com o preço informado, mesmo que de graça. Só ter DLC não conta. */
export const pricedGameIds = (purchases: Purchase[]) =>
  new Set(purchases.flatMap(({ kind, game_id }) => (kind === 'game' && game_id ? game_id : [])))

/** Anos com compras datadas, do mais recente para o mais antigo. */
export const yearsOf = (purchases: Purchase[]) =>
  [...new Set(purchases.flatMap(({ purchased_on }) => purchased_on?.slice(0, 4) ?? []))]
    .sort()
    .reverse()
