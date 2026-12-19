import { computed, ref } from 'vue'
import { api } from '@/api'
import { errorMessage } from '@/api/client'
import type { Purchase, PurchaseData } from '@/api/types'
import { pricedGameIds } from '@/lib/spending'
import { useLibrary } from './useLibrary'
import { useToasts } from './useToasts'

const COMMON_STORES = [
  'Steam',
  'Epic Games',
  'GOG',
  'Nuuvem',
  'PlayStation Store',
  'Nintendo eShop',
  'Microsoft Store',
  'Mídia física',
]

const purchases = ref<Purchase[]>([])
const monthlyLimit = ref<number | null>(null)
const state = ref<'loading' | 'ready' | 'error'>('loading')
const error = ref('')

let loading: Promise<void> | null = null

const { games } = useLibrary()
const { notifyError } = useToasts()

async function fetchSpending() {
  if (state.value === 'error') state.value = 'loading'
  try {
    const spending = await api.spending.get()
    purchases.value = spending.purchases
    monthlyLimit.value = spending.monthly_limit_cents
    state.value = 'ready'
  } catch (cause) {
    error.value = errorMessage(cause)
    state.value = 'error'
  }
}

function load(): Promise<void> {
  loading ??= fetchSpending().finally(() => (loading = null))
  return loading
}

async function ensureLoaded() {
  if (state.value !== 'ready') await load()
}

async function addPurchase(data: PurchaseData): Promise<Purchase> {
  const purchase = await api.spending.add(data)
  purchases.value = [purchase, ...purchases.value]
  return purchase
}

async function replacePurchase(id: string, data: PurchaseData) {
  const replaced = await api.spending.replace(id, data)
  purchases.value = purchases.value.map((item) => (item.id === id ? replaced : item))
}

/** Some na hora e volta se a API recusar. */
async function removePurchase(id: string) {
  const purchase = purchases.value.find((item) => item.id === id)
  if (!purchase) return
  purchases.value = purchases.value.filter((item) => item.id !== id)
  try {
    await api.spending.remove(id)
  } catch (cause) {
    purchases.value = [purchase, ...purchases.value]
    notifyError(`O gasto não foi apagado. ${errorMessage(cause)}`)
  }
}

async function saveMonthlyLimit(cents: number | null) {
  await api.spending.setLimit(cents)
  monthlyLimit.value = cents
}

/** Repete aqui o que o banco faz ao remover um jogo: o gasto fica, sem o vínculo. */
function detachGame(gameId: string) {
  purchases.value = purchases.value.map((item) =>
    item.game_id === gameId ? { ...item, game_id: null } : item,
  )
}

/** Jogos que ainda não têm preço, do mais jogado para o menos. */
const unpricedGames = computed(() => {
  const priced = pricedGameIds(purchases.value)
  return games.value
    .filter(({ id, status }) => status !== 'wishlist' && !priced.has(id))
    .sort((a, b) => b.hours_played - a.hours_played || a.title.localeCompare(b.title, 'pt-BR'))
})

const stores = computed(() => [
  ...new Set([...purchases.value.flatMap(({ store }) => store ?? []), ...COMMON_STORES]),
])

export function useSpending() {
  return {
    purchases,
    monthlyLimit,
    unpricedGames,
    stores,
    state,
    error,
    load,
    ensureLoaded,
    addPurchase,
    replacePurchase,
    removePurchase,
    saveMonthlyLimit,
    detachGame,
  }
}
