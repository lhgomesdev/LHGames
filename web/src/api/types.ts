// Contrato com a API. Espelha os schemas Pydantic de api/app/*/schemas.py.

export type GameStatus = 'wishlist' | 'backlog' | 'playing' | 'paused' | 'finished' | 'dropped'

export interface GameCreate {
  title: string
  platform: string
  status: GameStatus
  igdb_id: number | null
  cover_url: string | null
  backdrop_url: string | null
  summary: string | null
  genres: string[]
  release_year: number | null
  hours_to_beat: number | null
  hours_played: number
  rating: number | null // 1 a 10
  notes: string
}

export interface Game extends GameCreate {
  id: string
  started_at: string | null
  finished_at: string | null
  created_at: string
  updated_at: string
}

export type GameUpdate = Partial<
  Pick<Game, 'platform' | 'status' | 'hours_played' | 'rating' | 'notes'>
>

export interface LibraryStats {
  total: number
  by_status: Record<GameStatus, number>
  hours_played: number
  backlog_hours: number
  average_rating: number | null
}

export interface CatalogGame {
  igdb_id: number
  title: string
  cover_url: string | null
  backdrop_url: string | null
  summary: string | null
  genres: string[]
  platforms: string[]
  release_year: number | null
  hours_to_beat: number | null
}

export interface Memory {
  id: string
  content: string
  source: 'manual' | 'chat'
  created_at: string
  updated_at: string
}

export type ProposalStatus = 'pending' | 'confirmed' | 'dismissed'

interface ProposalBase {
  id: string
  status: ProposalStatus
}

/** Toda escrita sugerida pela IA chega como proposta e só vale após confirmação. */
export type Proposal =
  | (ProposalBase & { kind: 'add_game'; payload: GameCreate })
  | (ProposalBase & {
      kind: 'update_game'
      payload: { game_id: string; title: string; cover_url: string | null; changes: GameUpdate }
    })
  | (ProposalBase & { kind: 'save_memory'; payload: { content: string } })

export interface ToolTrace {
  name: string
  arguments: string // JSON enviado pelo modelo
  result: string // JSON devolvido ao modelo, cortado se for longo
  ok: boolean
  duration_ms: number
}

/** O que a IA fez para chegar à resposta. Cada passo é uma chamada ao modelo. */
export interface ChatTrace {
  model: string
  duration_ms: number
  steps: {
    duration_ms: number
    input_tokens: number
    output_tokens: number
    tools: ToolTrace[]
    corrected: boolean // prometeu cartões sem criar e a API pediu para corrigir
  }[]
}

export interface ChatMessage {
  id: string
  role: 'user' | 'assistant'
  content: string
  proposals: Proposal[]
  trace: ChatTrace | null // null nas mensagens do usuário e nas antigas
  created_at: string
}

export interface PlayNextRequest {
  minutes: number | null
  mood: string | null
  exclude_ids: string[]
}

export interface Recommendation {
  id: string
  game: Game
  reason: string
  source: 'ai' | 'rules' // 'rules' = IA desligada ou indisponível
  based_on: { games: Pick<Game, 'id' | 'title'>[]; memories: Pick<Memory, 'id' | 'content'>[] }
  accepted: boolean | null
}

export interface Health {
  status: 'ok'
  ai: boolean
  catalog: 'igdb' | 'sample'
}

// Rotas (todas em /api; Authorization: Bearer <token do Supabase>, exceto /health).
// Erros: { detail: string } em português, exibível ao usuário (422 traz detail: array).
//
// GET    /health                      -> Health
// GET    /games?status=&q=            -> Game[]
// POST   /games            GameCreate -> 201 Game (409 se duplicado)
// GET    /games/stats                 -> LibraryStats
// GET    /games/{id}                  -> Game
// PATCH  /games/{id}       GameUpdate -> Game
// DELETE /games/{id}                  -> 204
// GET    /catalog/search?q=           -> CatalogGame[] (502 se a IGDB falhar)
// GET    /memories                    -> Memory[]
// POST   /memories         {content}  -> 201 Memory
// PATCH  /memories/{id}    {content}  -> Memory
// DELETE /memories/{id}               -> 204
// GET    /chat/messages               -> ChatMessage[] (ordem cronológica)
// POST   /chat/messages    {content}  -> ChatMessage da IA (503 sem IA configurada, 502 se falhar)
// DELETE /chat/messages               -> 204
// POST   /proposals/{id}/confirm {payload?} -> Proposal (payload = versão editada; 409 se já resolvida)
// POST   /proposals/{id}/dismiss      -> Proposal
// POST   /play-next   PlayNextRequest -> Recommendation (404 se não há candidatos)
// POST   /play-next/{id}/feedback {accepted: boolean} -> Recommendation
