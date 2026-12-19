import { computed, ref, shallowRef, watch } from 'vue'
import { errorMessage } from '@/api/client'
import type { Game, Purchase } from '@/api/types'
import { formatMoneyInput } from '@/lib/money'
import { readStoredIds, storeIds } from '@/lib/storedIds'
import { useLibrary } from './useLibrary'
import { useSpending } from './useSpending'
import { useToasts } from './useToasts'

const SKIPPED_KEY = 'lhgames:gastos:pulados'

type FillAction =
  | { kind: 'skip'; game: Game }
  | { kind: 'price'; game: Game; cents: number; saved: Promise<Purchase | null> }

/** Uma rodada de preenchimento: um jogo por vez, salvando em segundo plano. */
export function useFillPrices() {
  const { games } = useLibrary()
  const { unpricedGames, addPurchase, removePurchase } = useSpending()
  const { notifyError } = useToasts()

  const queue = ref<string[]>([])
  const history = shallowRef<FillAction[]>([])
  const store = ref('')
  const amount = ref('')
  /** Valores que não foram salvos ou foram desfeitos, para não digitar de novo. */
  const drafts = new Map<string, string>()

  const current = computed(() => games.value.find(({ id }) => id === queue.value[0]))
  const prices = computed(() => history.value.filter((action) => action.kind === 'price'))
  const total = computed(() => history.value.length + queue.value.length)

  watch(
    () => current.value?.id,
    (id) => (amount.value = (id && drafts.get(id)) || ''),
  )

  /** Os pulados de outras visitas voltam por último. */
  function start() {
    const skipped = new Set(readStoredIds(SKIPPED_KEY))
    const ids = unpricedGames.value.map(({ id }) => id)
    queue.value = [...ids.filter((id) => !skipped.has(id)), ...ids.filter((id) => skipped.has(id))]
    history.value = []
  }

  function finish(action: FillAction) {
    queue.value = queue.value.filter((id) => id !== action.game.id)
    history.value = [...history.value, action]
  }

  function setSkipped(id: string, skipped: boolean) {
    const others = readStoredIds(SKIPPED_KEY).filter((stored) => stored !== id)
    storeIds(SKIPPED_KEY, skipped ? [...others, id] : others)
  }

  function setPrice(cents: number) {
    const game = current.value
    if (!game) return
    setSkipped(game.id, false)
    const action: FillAction = { kind: 'price', game, cents, saved: save(game, cents) }
    finish(action)
    void action.saved.then((purchase) => {
      if (!purchase && history.value.includes(action)) returnToQueue(action)
    })
  }

  async function save(game: Game, cents: number): Promise<Purchase | null> {
    try {
      return await addPurchase({
        title: game.title,
        amount_cents: cents,
        kind: 'game',
        game_id: game.id,
        platform: game.platform,
        store: store.value.trim() || null,
        purchased_on: null,
        note: '',
      })
    } catch (cause) {
      notifyError(`O valor de ${game.title} não foi salvo. ${errorMessage(cause)}`)
      return null
    }
  }

  /** Volta logo atrás do jogo atual, para não trocá-lo enquanto o próximo valor é digitado. */
  function returnToQueue({ game, cents }: Extract<FillAction, { kind: 'price' }>) {
    history.value = history.value.filter((action) => action.game !== game)
    drafts.set(game.id, formatMoneyInput(cents))
    queue.value = [...queue.value.slice(0, 1), game.id, ...queue.value.slice(1)]
  }

  function skip() {
    const game = current.value
    if (!game) return
    setSkipped(game.id, true)
    finish({ kind: 'skip', game })
  }

  function undo() {
    const action = history.value.at(-1)
    if (!action) return
    history.value = history.value.slice(0, -1)
    if (action.kind === 'skip') {
      setSkipped(action.game.id, false)
    } else {
      drafts.set(action.game.id, formatMoneyInput(action.cents))
      void action.saved.then((purchase) => purchase && removePurchase(purchase.id))
    }
    queue.value = [action.game.id, ...queue.value]
  }

  return { current, amount, store, history, prices, total, start, setPrice, skip, undo }
}
