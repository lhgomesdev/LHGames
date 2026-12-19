import { computed, reactive, ref, shallowRef, watch } from 'vue'
import type { Game, GameStatus, GameUpdate } from '@/api/types'
import { useLibrary } from './useLibrary'

const SKIPPED_KEY = 'lhgames:avaliar:pulados'
const PLAYED_STATUSES: GameStatus[] = ['playing', 'paused', 'finished', 'dropped', 'endless']

interface ActionBase {
  gameId: string
  title: string
}
type SavedAction =
  | (ActionBase & { kind: 'rating'; rating: number; before: GameUpdate })
  | (ActionBase & { kind: 'status' | 'note'; before: GameUpdate })
export type RateAction = SavedAction | (ActionBase & { kind: 'skip' })

const { games, updateGame } = useLibrary()

const queue = ref<string[]>([])
/** O que foi feito nesta visita, do mais antigo ao mais novo. */
const history = shallowRef<RateAction[]>([])
const skipped = ref<string[]>(readSkipped())
/** Texto digitado que o servidor ainda não aceitou. Sobrevive a uma falha e à troca de tela. */
const drafts = reactive(new Map<string, string>())
const savesInFlight = ref(0)

watch(skipped, (ids) => localStorage.setItem(SKIPPED_KEY, JSON.stringify(ids)))

function readSkipped(): string[] {
  try {
    const ids: unknown = JSON.parse(localStorage.getItem(SKIPPED_KEY) ?? '[]')
    return Array.isArray(ids) ? ids.filter((id) => typeof id === 'string') : []
  } catch {
    return []
  }
}

const findGame = (id: string) => games.value.find((game) => game.id === id)

/** Jogados e sem nota, do mais jogado para o menos. */
const unrated = computed(() =>
  games.value
    .filter(
      ({ rating, status, hours_played }) =>
        rating === null &&
        status !== 'wishlist' &&
        (hours_played > 0 || PLAYED_STATUSES.includes(status)),
    )
    .sort((a, b) => b.hours_played - a.hours_played || a.title.localeCompare(b.title, 'pt-BR')),
)
const neverSkipped = computed(() => unrated.value.filter(({ id }) => !skipped.value.includes(id)))

const cards = computed(() => queue.value.flatMap((id) => findGame(id) ?? []))
const current = computed<Game | undefined>(() => cards.value[0])
const ratings = computed(() => history.value.filter((action) => action.kind === 'rating'))
const skips = computed(() => history.value.filter((action) => action.kind === 'skip'))
const done = computed(() => ratings.value.length + skips.value.length)
const total = computed(() => done.value + cards.value.length)

const note = computed({
  get: () => (current.value ? (drafts.get(current.value.id) ?? current.value.notes) : ''),
  set: (text) => {
    if (current.value) drafts.set(current.value.id, text)
  },
})

const hasUnsaved = computed(
  () => savesInFlight.value > 0 || [...drafts].some(([id, text]) => findGame(id)?.notes !== text),
)
const warnBeforeUnload = (event: BeforeUnloadEvent) => event.preventDefault()
watch(hasUnsaved, (unsaved) => {
  if (unsaved) window.addEventListener('beforeunload', warnBeforeUnload)
  else window.removeEventListener('beforeunload', warnBeforeUnload)
})

/** A ordem é decidida aqui e não muda quando as notas são salvas. */
function startSession() {
  history.value = []
  const returning = unrated.value.filter(({ id }) => skipped.value.includes(id))
  queue.value = [...neverSkipped.value, ...returning].map(({ id }) => id)
}

function leaveQueue(id: string) {
  queue.value = queue.value.filter((queued) => queued !== id)
}

function moveToFront(id: string) {
  leaveQueue(id)
  queue.value = [id, ...queue.value]
}

/** Depois de uma falha, o jogo volta logo atrás do cartão atual, para não trocá-lo no meio. */
function returnToQueue(id: string) {
  const isWaiting = queue.value.includes(id) || skipped.value.includes(id)
  if (isWaiting || findGame(id)?.rating !== null) return
  queue.value = [...queue.value.slice(0, 1), id, ...queue.value.slice(1)]
}

/** Um pedido só pode levar mais de uma ação (nota e anotação), que falham juntas. */
async function save(actions: SavedAction[], gameId: string, changes: GameUpdate) {
  history.value = [...history.value, ...actions]
  savesInFlight.value++
  const saved = await updateGame(gameId, changes)
  savesInFlight.value--
  if (saved) {
    if (drafts.get(gameId) === changes.notes) drafts.delete(gameId)
    return
  }
  history.value = history.value.filter((item) => !actions.some((action) => action === item))
  returnToQueue(gameId)
}

function noteActions(game: Game): SavedAction[] {
  const draft = drafts.get(game.id)
  if (draft === undefined || draft === game.notes) return []
  return [{ kind: 'note', gameId: game.id, title: game.title, before: { notes: game.notes } }]
}

function saveNote() {
  const game = current.value
  if (!game) return
  const actions = noteActions(game)
  if (actions.length) void save(actions, game.id, { notes: drafts.get(game.id) })
  else if (savesInFlight.value === 0) drafts.delete(game.id)
}

function rate(rating: number) {
  const game = current.value
  if (!game) return
  const { id: gameId, title } = game
  const notes = drafts.get(gameId)
  const changes: GameUpdate = notes === undefined ? { rating } : { rating, notes }
  const action: SavedAction = {
    kind: 'rating',
    gameId,
    title,
    rating,
    before: { rating: game.rating },
  }
  skipped.value = skipped.value.filter((id) => id !== gameId)
  leaveQueue(gameId)
  void save([...noteActions(game), action], gameId, changes)
}

function setStatus(status: GameStatus) {
  const game = current.value
  if (!game || game.status === status) return
  const { id: gameId, title } = game
  const action: SavedAction = { kind: 'status', gameId, title, before: { status: game.status } }
  void save([action], gameId, { status })
}

function skip() {
  const game = current.value
  if (!game) return
  saveNote()
  const { id: gameId, title } = game
  skipped.value = [...skipped.value.filter((id) => id !== gameId), gameId]
  leaveQueue(gameId)
  history.value = [...history.value, { kind: 'skip', gameId, title }]
}

async function revert(action: SavedAction) {
  savesInFlight.value++
  await updateGame(action.gameId, action.before)
  savesInFlight.value--
}

function undo(): RateAction | undefined {
  const action = history.value.at(-1)
  if (!action) return
  history.value = history.value.slice(0, -1)
  if (action.kind === 'skip') {
    skipped.value = skipped.value.filter((id) => id !== action.gameId)
  } else {
    if (action.kind === 'note') drafts.delete(action.gameId)
    void revert(action)
  }
  if (action.kind === 'rating' || action.kind === 'skip') moveToFront(action.gameId)
  return action
}

function reviewSkipped() {
  const ids = skips.value.map(({ gameId }) => gameId)
  history.value = history.value.filter(({ kind }) => kind !== 'skip')
  queue.value = [...queue.value, ...ids]
}

export function useRateDeck() {
  return {
    unrated,
    neverSkipped,
    cards,
    current,
    note,
    history,
    ratings,
    skips,
    done,
    total,
    startSession,
    rate,
    skip,
    setStatus,
    saveNote,
    undo,
    reviewSkipped,
  }
}
