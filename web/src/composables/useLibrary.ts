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

/**
 * Uma lista pedida antes de uma mudança chega velha e desfaria o que está na tela.
 * `revision` conta as mudanças; `pendingWrites` são as que a API ainda não respondeu.
 */
let revision = 0
const pendingWrites = new Set<Promise<unknown>>()

const { notifyError } = useToasts()

function trackWrite<T>(write: Promise<T>): Promise<T> {
  revision++
  pendingWrites.add(write)
  const forget = () => pendingWrites.delete(write)
  write.then(forget, forget)
  return write
}

function replaceGame(game: Game) {
  games.value = games.value.map((current) => (current.id === game.id ? game : current))
}

async function fetchLatest(): Promise<Game[]> {
  for (;;) {
    await Promise.allSettled(pendingWrites)
    const requested = revision
    const latest = await api.games.list()
    if (revision === requested) return latest
  }
}

/** Mantém o objeto dos jogos que não mudaram, para a tela redesenhar só os outros. */
function reuseUnchanged(latest: Game[]): Game[] {
  const current = new Map(games.value.map((game) => [game.id, game]))
  return latest.map((game) => {
    const known = current.get(game.id)
    return known && JSON.stringify(known) === JSON.stringify(game) ? known : game
  })
}

async function fetchGames(silent: boolean) {
  if (state.value === 'error') state.value = 'loading'
  try {
    games.value = reuseUnchanged(await fetchLatest())
    state.value = 'ready'
  } catch (cause) {
    error.value = errorMessage(cause)
    // Uma atualização que falha não deve apagar o que já está na tela.
    if (state.value !== 'ready') state.value = 'error'
    else if (!silent) notifyError(error.value)
  }
}

/** Com `silent`, uma falha não vira aviso se já houver jogos na tela. */
function refresh({ silent = false } = {}): Promise<void> {
  // Quem chama quer ver o que acabou de mudar: uma busca já em andamento precisa recomeçar.
  revision++
  loading ??= fetchGames(silent).finally(() => (loading = null))
  return loading
}

async function ensureLoaded() {
  if (state.value !== 'ready') await (loading ?? refresh())
}

async function createGame(data: GameCreate): Promise<Game> {
  const game = await trackWrite(api.games.create(data))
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
  await trackWrite(edits.tail)
  return saved
}

async function removeGame(id: string): Promise<boolean> {
  const index = games.value.findIndex((game) => game.id === id)
  const game = games.value[index]
  if (!game) return false
  games.value = games.value.filter((item) => item.id !== id)
  try {
    await trackWrite(api.games.remove(id))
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
