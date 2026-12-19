import { request } from './client'
import type {
  Achievement,
  CatalogGame,
  ChatMessage,
  Game,
  GameCreate,
  GameStatus,
  GameUpdate,
  Memory,
  PlayNextRequest,
  Proposal,
  Purchase,
  PurchaseData,
  Recommendation,
  Spending,
  SteamGame,
  SteamImportResult,
  SteamSyncResult,
} from './types'

export const api = {
  games: {
    list: () => request<Game[]>('/games'),
    create: (body: GameCreate) => request<Game>('/games', { method: 'POST', body }),
    update: (id: string, body: GameUpdate) =>
      request<Game>(`/games/${id}`, { method: 'PATCH', body }),
    remove: (id: string) => request<void>(`/games/${id}`, { method: 'DELETE' }),
    achievements: (id: string) => request<Achievement[]>(`/games/${id}/achievements`),
  },
  catalog: {
    search: (q: string, signal: AbortSignal) =>
      request<CatalogGame[]>(`/catalog/search?q=${encodeURIComponent(q)}`, { signal }),
  },
  steam: {
    games: () => request<SteamGame[]>('/steam/games'),
    import: (games: { steam_app_id: number; status: GameStatus }[]) =>
      request<SteamImportResult>('/steam/import', { method: 'POST', body: { games } }),
    sync: () => request<SteamSyncResult>('/steam/sync', { method: 'POST' }),
  },
  spending: {
    get: () => request<Spending>('/spending'),
    add: (body: PurchaseData) =>
      request<Purchase>('/spending/purchases', { method: 'POST', body }),
    replace: (id: string, body: PurchaseData) =>
      request<Purchase>(`/spending/purchases/${id}`, { method: 'PUT', body }),
    remove: (id: string) => request<void>(`/spending/purchases/${id}`, { method: 'DELETE' }),
    setLimit: (monthly_limit_cents: number | null) =>
      request<void>('/spending/limit', { method: 'PUT', body: { monthly_limit_cents } }),
  },
  memories: {
    list: () => request<Memory[]>('/memories'),
    create: (content: string) => request<Memory>('/memories', { method: 'POST', body: { content } }),
    update: (id: string, content: string) =>
      request<Memory>(`/memories/${id}`, { method: 'PATCH', body: { content } }),
    remove: (id: string) => request<void>(`/memories/${id}`, { method: 'DELETE' }),
  },
  chat: {
    list: () => request<ChatMessage[]>('/chat/messages'),
    send: (content: string) =>
      request<ChatMessage>('/chat/messages', { method: 'POST', body: { content } }),
    clear: () => request<void>('/chat/messages', { method: 'DELETE' }),
  },
  proposals: {
    confirm: (id: string, payload: Proposal['payload']) =>
      request<Proposal>(`/proposals/${id}/confirm`, { method: 'POST', body: { payload } }),
    dismiss: (id: string) => request<Proposal>(`/proposals/${id}/dismiss`, { method: 'POST' }),
  },
  playNext: {
    ask: (body: PlayNextRequest) => request<Recommendation>('/play-next', { method: 'POST', body }),
    feedback: (id: string, accepted: boolean) =>
      request<Recommendation>(`/play-next/${id}/feedback`, { method: 'POST', body: { accepted } }),
  },
}
