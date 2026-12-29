// Contrato com a API. Espelha os schemas Pydantic de api/app/*/schemas.py.

export type GameStatus =
  | 'wishlist'
  | 'backlog'
  | 'playing'
  | 'paused'
  | 'finished'
  | 'dropped'
  | 'endless' // online ou para jogar com amigos: não se zera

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
  achievements: { unlocked: number; total: number } | null // null sem conquistas ou sem Steam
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

/** `purchases` não existe nas propostas antigas. */
export type AddGamePayload = GameCreate & { purchases?: PurchaseDetails[] }

export type ProposalStatus = 'pending' | 'confirmed' | 'dismissed'

interface ProposalBase {
  id: string
  status: ProposalStatus
}

/** Toda escrita sugerida pela IA chega como proposta e só vale após confirmação. */
export type Proposal =
  | (ProposalBase & { kind: 'add_game'; payload: AddGamePayload })
  | (ProposalBase & {
      kind: 'update_game'
      payload: { game_id: string; title: string; cover_url: string | null; changes: GameUpdate }
    })
  | (ProposalBase & { kind: 'add_purchase'; payload: PurchaseData })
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

/** Como a sugestão foi escolhida. Os candidatos vêm da maior para a menor pontuação. */
export interface RecommendationTrace {
  model: string | null // null quando a IA está desligada
  duration_ms: number
  input_tokens: number
  output_tokens: number
  // Por que a escolha saiu por regras; null quando a IA escolheu
  fallback: 'not_configured' | 'unavailable' | 'invalid_reply' | null
  reply: string | null // resposta crua da IA, cortada se for longa
  candidates: {
    game_id: string
    title: string
    score: number
    chosen: boolean
    factors: { kind: string; label: string; points: number }[]
  }[]
}

export interface Recommendation {
  id: string
  game: Game
  reason: string
  source: 'ai' | 'rules' // 'rules' = IA desligada ou indisponível
  based_on: { games: Pick<Game, 'id' | 'title'>[]; memories: Pick<Memory, 'id' | 'content'>[] }
  accepted: boolean | null
  trace: RecommendationTrace | null // null nas antigas
}

export interface SteamGame {
  steam_app_id: number
  title: string
  cover_url: string | null
  hours_played: number
  last_played_at: string | null
  igdb_id: number | null // null quando a IGDB não conhece o jogo (pode ser um programa)
  hours_to_beat: number | null
  suggested_status: GameStatus
  // Já está na biblioteca: importar só vincula e atualiza as horas, nunca o status
  library_game: Pick<Game, 'id' | 'status' | 'hours_played'> | null
}

export interface SteamImportResult {
  added: number
  updated: number
}

export interface SteamSyncResult {
  synced: boolean // false quando a última sincronização ainda é recente
  updated: number // jogos cujas horas aumentaram
  synced_at: string
}

/** A Steam não informa a data em que cada conquista foi desbloqueada. */
export interface Achievement {
  name: string
  description: string | null // null nas secretas ainda bloqueadas
  icon_url: string | null
  unlocked: boolean
  hidden: boolean
  global_percent: number | null // quantos jogadores têm
}

export type PurchaseKind = 'game' | 'dlc' | 'microtransaction' | 'subscription' | 'other'

/** Um gasto. Zero é de graça; jogo sem compra do tipo `game` é valor não informado. */
export interface PurchaseDetails {
  amount_cents: number // centavos de real, inteiro
  kind: PurchaseKind
  store: string | null
  purchased_on: string | null // AAAA-MM-DD; null quando não se sabe
  note: string
}

export interface PurchaseData extends PurchaseDetails {
  title: string // cópia do nome: continua aqui se o jogo sair da biblioteca
  game_id: string | null // sempre null em assinaturas
  platform: string | null
}

export interface Purchase extends PurchaseData {
  id: string
  created_at: string
  updated_at: string
}

/** Os totais são somados no front (lib/spending.ts), que já tem os jogos e as horas. */
export interface Spending {
  monthly_limit_cents: number | null
  purchases: Purchase[]
}

export interface Health {
  status: 'ok'
  ai: boolean
  catalog: 'igdb' | 'sample'
  steam: boolean // importação da Steam configurada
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
// GET    /steam/games                 -> SteamGame[] (503 sem chave, 502 se a Steam falhar ou o perfil for privado)
// POST   /steam/import {games: {steam_app_id, status}[]} -> SteamImportResult
// POST   /steam/sync                  -> SteamSyncResult (horas e conquistas dos jogos vinculados; mesmos erros)
// GET    /games/{id}/achievements     -> Achievement[] (404 se o jogo não tem conquistas, 502 se a Steam falhar)
// GET    /spending                    -> Spending
// POST   /spending/purchases      PurchaseData -> 201 Purchase (404 se o jogo não existe)
// PUT    /spending/purchases/{id} PurchaseData -> Purchase (troca a compra inteira)
// DELETE /spending/purchases/{id}     -> 204
// PUT    /spending/limit {monthly_limit_cents: number | null} -> o mesmo corpo (null remove)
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
