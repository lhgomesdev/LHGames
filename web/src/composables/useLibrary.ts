import { computed, ref } from 'vue'
import { api } from '@/api'
import { errorMessage } from '@/api/client'
import type { Game, GameCreate, GameUpdate } from '@/api/types'
import { useToasts } from './useToasts'

const games = ref<Game[]>([])
const state = ref<'loading' | 'ready' | 'error'>('loading')
const error = ref('')

let loading: Promise<void> | null = null

/**
 * Edições de um mesmo jogo vão para a API em fila, para chegarem na ordem dos cliques.
 * `confirmed` é a última versão que o servidor aceitou: quando a fila esvazia, ela vale.
 */
interface PendingEdits {
  confirmed: Game
  count: number
  tail: Promise<void>
}
const pendingEdits = new Map<string, PendingEdits>()

const { notifyError } = useToasts()

function replaceGame(game: Game) {
  games.value = games.value.map((current) => (current.id === game.id ? game : current))
}

async function fetchGames() {
  if (state.value === 'error') state.value = 'loading'
  try {
    games.value = await api.games.list()
    state.value = 'ready'
  } catch (cause) {
    error.value = errorMessage(cause)
    // Uma atualização que falha não deve apagar o que já está na tela.
    if (state.value !== 'ready') state.value = 'error'
    else notifyError(error.value)
  }
}

function refresh(): Promise<void> {
  loading ??= fetchGames().finally(() => (loading = null))
  return loading
}

async function ensureLoaded() {
  if (state.value !== 'ready') await refresh()
}

async function createGame(data: GameCreate): Promise<Game> {
  const game = await api.games.create(data)
  games.value = [game, ...games.value]
  return game
}

/** Aplica na hora e desfaz se a API recusar. Devolve se a mudança foi salva. */
async function updateGame(id: string, changes: GameUpdate): Promise<boolean> {
  const game = games.value.find((item) => item.id === id)
  if (!game) return false

  const edits = pendingEdits.get(id) ?? { confirmed: game, count: 0, tail: Promise.resolve() }
  pendingEdits.set(id, edits)
  edits.count++
  replaceGame({ ...game, ...changes })

  let saved = true
  edits.tail = edits.tail.then(async () => {
    try {
      edits.confirmed = await api.games.update(id, changes)
    } catch (cause) {
      saved = false
      notifyError(`A mudança não foi salva. ${errorMessage(cause)}`)
    }
    if (--edits.count === 0) {
      pendingEdits.delete(id)
      replaceGame(edits.confirmed)
    }
  })
  await edits.tail
  return saved
}

async function removeGame(id: string): Promise<boolean> {
  const index = games.value.findIndex((game) => game.id === id)
  const game = games.value[index]
  if (!game) return false
  games.value = games.value.filter((item) => item.id !== id)
  try {
    await api.games.remove(id)
    return true
  } catch (cause) {
    const restored = [...games.value]
    restored.splice(index, 0, game)
    games.value = restored
    notifyError(`O jogo não foi removido. ${errorMessage(cause)}`)
    return false
  }
}

/** Plataformas já usadas, da mais comum para a menos comum. */
const platforms = computed(() => {
  const counts = new Map<string, number>()
  for (const { platform } of games.value) counts.set(platform, (counts.get(platform) ?? 0) + 1)
  return [...counts].sort((a, b) => b[1] - a[1]).map(([platform]) => platform)
})

export function useLibrary() {
  return {
    games,
    platforms,
    state,
    error,
    ensureLoaded,
    refresh,
    createGame,
    updateGame,
    removeGame,
  }
}
