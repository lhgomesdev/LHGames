import { ApiError } from '@/api/client'
import type {
  CatalogGame,
  ChatMessage,
  Game,
  GameCreate,
  GameUpdate,
  Memory,
  PlayNextRequest,
  Proposal,
  Purchase,
  PurchaseData,
  Recommendation,
} from '@/api/types'
import { normalize } from '@/lib/format'
import { CATALOG, GAMES, MEMORIES, PURCHASES } from './data'

// Faz o papel da API na demonstração. Tudo fica na memória: recarregar a página restaura o início.

const now = () => new Date().toISOString()
const newId = () => crypto.randomUUID()
const stamps = () => ({ created_at: now(), updated_at: now() })

function fromCatalog({ platforms, ...game }: CatalogGame): GameCreate {
  return { ...game, platform: platforms[0] ?? '', status: 'backlog', hours_played: 0, rating: null, notes: '' }
}

function monthsAgo(count: number): string {
  const today = new Date()
  const date = new Date(today.getFullYear(), today.getMonth() - count, 1)
  return `${date.getFullYear()}-${String(date.getMonth() + 1).padStart(2, '0')}-01`
}

const catalogGame = (igdbId: number) => CATALOG.find(({ igdb_id }) => igdb_id === igdbId)!

const newGame = (data: GameCreate): Game => ({
  ...data,
  id: newId(),
  started_at: null,
  finished_at: null,
  achievements: null,
  ...stamps(),
})
const newMemory = (content: string, source: Memory['source']): Memory => ({
  id: newId(),
  content,
  source,
  ...stamps(),
})
const newMessage = (
  role: ChatMessage['role'],
  content: string,
  proposals: Proposal[] = [],
): ChatMessage => ({ id: newId(), role, content, proposals, trace: null, created_at: now() })

let games = GAMES.map(({ igdb_id, status, hours, rating, notes }) =>
  newGame({ ...fromCatalog(catalogGame(igdb_id)), status, hours_played: hours, rating, notes }),
)
let memories = MEMORIES.map((content) => newMemory(content, 'manual'))
let purchases: Purchase[] = PURCHASES.map(({ igdb_id, kind, cents, monthsAgo: count }) => ({
  id: newId(),
  title: catalogGame(igdb_id).title,
  amount_cents: cents,
  kind,
  game_id: games.find((game) => game.igdb_id === igdb_id)?.id ?? null,
  platform: null,
  store: 'Steam',
  purchased_on: monthsAgo(count),
  note: '',
  ...stamps(),
}))
let monthlyLimit: number | null = 10_000
const recommendations = new Map<string, Recommendation>()
let messages: ChatMessage[] = [
  newMessage('user', 'Gostei muito de Outer Wilds. O que você me indica de curto e com boa história?'),
  newMessage(
    'assistant',
    'Firewatch combina com isso: dá para terminar em umas 4 horas e a história carrega o jogo. ' +
      'Deixei dois cartões abaixo. Nada é salvo sem a sua confirmação.',
    [
      { id: newId(), status: 'pending', kind: 'add_game', payload: fromCatalog(catalogGame(-10)) },
      {
        id: newId(),
        status: 'pending',
        kind: 'save_memory',
        payload: { content: 'Gosta de jogos curtos em que a história é o principal.' },
      },
    ],
  ),
]

const CHAT_REPLY =
  'Esta é uma demonstração com dados fictícios, então a IA está desligada aqui. ' +
  'Na conversa acima dá para confirmar os cartões e ver a biblioteca e as memórias mudarem.'

function find<T extends { id: string }>(items: T[], id: string | undefined): T {
  const item = items.find((candidate) => candidate.id === id)
  if (!item) throw new ApiError(404, 'Não encontrado.')
  return item
}

function addGame(data: GameCreate): Game {
  if (games.some(({ title }) => normalize(title) === normalize(data.title))) {
    throw new ApiError(409, 'Esse jogo já está na biblioteca.')
  }
  const game = newGame(data)
  games = [...games, game]
  return game
}

function addPurchase(data: PurchaseData): Purchase {
  const purchase = { ...data, id: newId(), ...stamps() }
  purchases = [...purchases, purchase]
  return purchase
}

function resolve(id: string | undefined, status: 'confirmed' | 'dismissed', payload?: unknown) {
  const proposal = find(messages.flatMap((message) => message.proposals), id)
  if (proposal.status !== 'pending') throw new ApiError(409, 'Esse cartão já foi resolvido.')
  const resolved = { ...proposal, ...(payload ? { payload } : {}), status } as Proposal
  if (status === 'confirmed') {
    if (resolved.kind === 'add_game') {
      const { purchases: bought = [], ...data } = resolved.payload
      const { id: game_id, title, platform } = addGame(data)
      for (const details of bought) addPurchase({ ...details, game_id, title, platform })
    } else if (resolved.kind === 'add_purchase') addPurchase(resolved.payload)
    else if (resolved.kind === 'save_memory') memories = [...memories, newMemory(resolved.payload.content, 'chat')]
    else Object.assign(find(games, resolved.payload.game_id), resolved.payload.changes)
  }
  messages = messages.map((message) => ({
    ...message,
    proposals: message.proposals.map((item) => (item.id === id ? resolved : item)),
  }))
  return resolved
}

/** Versão reduzida das regras da API (api/app/agent/ranking.py): gênero, andamento e tempo. */
function playNext({ minutes, exclude_ids }: PlayNextRequest): Recommendation {
  const liked = games.filter(({ rating }) => (rating ?? 0) >= 8)
  const candidates = games
    .filter(({ id, status }) => ['backlog', 'playing', 'paused'].includes(status) && !exclude_ids.includes(id))
    .map((game) => {
      const similar = liked.filter(
        (other) => other.id !== game.id && other.genres.some((genre) => game.genres.includes(genre)),
      )
      const factors: { kind: string; label: string; points: number }[] = []
      if (similar.length) factors.push({ kind: 'taste', label: 'Afinidade de gênero', points: similar.length })
      if (game.status === 'playing') factors.push({ kind: 'momentum', label: 'Já começado', points: 1.5 })
      const minutesLeft = ((game.hours_to_beat ?? 0) - game.hours_played) * 60
      if (minutes && minutesLeft > 0 && minutesLeft <= minutes) {
        factors.push({ kind: 'session', label: 'Tempo disponível', points: 0.5 })
      }
      return { game, similar, factors, score: factors.reduce((sum, { points }) => sum + points, 0) }
    })
    .sort((a, b) => b.score - a.score || a.game.title.localeCompare(b.game.title))

  const best = candidates[0]
  if (!best) throw new ApiError(404, 'Não há mais jogos para sugerir agora.')
  const titles = best.similar.slice(0, 2).map(({ title }) => title).join(' e ')
  const recommendation: Recommendation = {
    id: newId(),
    game: best.game,
    reason: titles
      ? `${best.game.title} combina com o que você curtiu em ${titles}.`
      : `${best.game.title} está esperando a vez na sua biblioteca. Que tal hoje?`,
    source: 'rules',
    based_on: { games: best.similar.slice(0, 2).map(({ id, title }) => ({ id, title })), memories: [] },
    accepted: null,
    trace: {
      model: null,
      duration_ms: 0,
      input_tokens: 0,
      output_tokens: 0,
      fallback: 'not_configured',
      reply: null,
      candidates: candidates.slice(0, 5).map(({ game, score, factors }) => ({
        game_id: game.id,
        title: game.title,
        score,
        factors,
        chosen: game.id === best.game.id,
      })),
    },
  }
  recommendations.set(recommendation.id, recommendation)
  return recommendation
}

function route(method: string, path: string, body: unknown): unknown {
  const url = new URL(path, 'http://demo')
  const [resource, a, b] = url.pathname.split('/').filter(Boolean)

  switch (`${method} ${resource}`) {
    case 'GET games':
      return a ? [] : games
    case 'POST games':
      return addGame(body as GameCreate)
    case 'PATCH games':
      return Object.assign(find(games, a), body as GameUpdate, { updated_at: now() })
    case 'DELETE games':
      games = games.filter(({ id }) => id !== a)
      purchases = purchases.map((item) => (item.game_id === a ? { ...item, game_id: null } : item))
      return
    case 'GET catalog': {
      const query = normalize(url.searchParams.get('q') ?? '')
      return CATALOG.filter(({ title }) => normalize(title).includes(query))
    }
    case 'GET spending':
      return { monthly_limit_cents: monthlyLimit, purchases }
    case 'POST spending':
      return addPurchase(body as PurchaseData)
    case 'PUT spending':
      if (a === 'limit') {
        monthlyLimit = (body as { monthly_limit_cents: number | null }).monthly_limit_cents
        return body
      }
      return Object.assign(find(purchases, b), body as PurchaseData, { updated_at: now() })
    case 'DELETE spending':
      purchases = purchases.filter(({ id }) => id !== b)
      return
    case 'GET memories':
      return memories
    case 'POST memories': {
      const memory = newMemory((body as { content: string }).content, 'manual')
      memories = [...memories, memory]
      return memory
    }
    case 'PATCH memories':
      return Object.assign(find(memories, a), body as { content: string }, { updated_at: now() })
    case 'DELETE memories':
      memories = memories.filter(({ id }) => id !== a)
      return
    case 'GET chat':
      return messages
    case 'POST chat': {
      const reply = newMessage('assistant', CHAT_REPLY)
      messages = [...messages, newMessage('user', (body as { content: string }).content), reply]
      return reply
    }
    case 'DELETE chat':
      messages = []
      return
    case 'POST proposals':
      return b === 'confirm'
        ? resolve(a, 'confirmed', (body as { payload?: unknown }).payload)
        : resolve(a, 'dismissed')
    case 'POST play-next': {
      if (!a) return playNext(body as PlayNextRequest)
      const recommendation = find([...recommendations.values()], a)
      return Object.assign(recommendation, body as { accepted: boolean })
    }
  }
  throw new ApiError(404, 'Isso não está disponível na demonstração.')
}

/** Mesma assinatura de uma chamada à API. Copia a resposta, como faria a rede. */
export async function handle<T>(method: string, path: string, body?: unknown): Promise<T> {
  const input = body === undefined ? undefined : JSON.parse(JSON.stringify(body))
  const output = route(method, path, input)
  return (output === undefined ? undefined : JSON.parse(JSON.stringify(output))) as T
}
