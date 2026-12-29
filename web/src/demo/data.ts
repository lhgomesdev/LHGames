import type { CatalogGame, GameStatus, PurchaseKind } from '@/api/types'

const PC = 'PC (Microsoft Windows)'
const SWITCH = 'Nintendo Switch'

const entry = (
  igdb_id: number,
  title: string,
  release_year: number,
  hours_to_beat: number,
  genres: string[],
  platform: string,
  summary: string,
): CatalogGame => ({
  igdb_id,
  title,
  release_year,
  hours_to_beat,
  genres,
  platforms: [platform],
  summary,
  cover_url: null,
  backdrop_url: null,
})

export const CATALOG: CatalogGame[] = [
  entry(-1, 'Hades', 2020, 23, ['Hack and slash', 'RPG'], SWITCH, 'O filho de Hades tenta fugir do submundo.'),
  entry(-2, 'Outer Wilds', 2019, 17, ['Aventura', 'Quebra-cabeça'], PC, 'Um sistema solar preso em um ciclo de 22 minutos.'),
  entry(-3, 'Portal 2', 2011, 9, ['Quebra-cabeça', 'Plataforma'], PC, 'Portais, humor e uma inteligência artificial rancorosa.'),
  entry(-4, 'Stardew Valley', 2016, 53, ['Simulação', 'RPG'], SWITCH, 'Uma fazenda antiga e uma vida nova no campo.'),
  entry(-5, 'Celeste', 2018, 8, ['Plataforma'], SWITCH, 'A subida de uma montanha difícil, por dentro e por fora.'),
  entry(-6, 'Disco Elysium', 2019, 24, ['RPG', 'Aventura'], PC, 'Um detetive sem memória investiga um crime e a si mesmo.'),
  entry(-7, 'Slay the Spire', 2019, 30, ['Cartas', 'Estratégia'], PC, 'Monte um baralho novo a cada subida da torre.'),
  entry(-8, 'Hollow Knight', 2017, 27, ['Plataforma', 'Aventura'], SWITCH, 'Um reino de insetos em ruínas, cheio de caminhos.'),
  entry(-9, 'Return of the Obra Dinn', 2018, 8, ['Quebra-cabeça', 'Aventura'], PC, 'Descubra o destino de cada tripulante de um navio.'),
  entry(-10, 'Firewatch', 2016, 4, ['Aventura'], PC, 'Um verão isolado em uma torre de vigia.'),
]

export interface DemoGame {
  igdb_id: number
  status: GameStatus
  hours: number
  rating: number | null
  notes: string
}

export const GAMES: DemoGame[] = [
  { igdb_id: -2, status: 'finished', hours: 21, rating: 10, notes: 'Descobrir tudo sozinho.' },
  { igdb_id: -3, status: 'finished', hours: 10, rating: 9, notes: 'Humor e puzzles no ponto.' },
  { igdb_id: -1, status: 'playing', hours: 17, rating: 9, notes: 'Uma partida antes de dormir.' },
  { igdb_id: -6, status: 'paused', hours: 6, rating: null, notes: 'Parei no segundo dia.' },
  { igdb_id: -8, status: 'dropped', hours: 9, rating: 5, notes: 'Cansei de me perder no mapa.' },
  { igdb_id: -9, status: 'backlog', hours: 0, rating: null, notes: '' },
  { igdb_id: -5, status: 'backlog', hours: 0, rating: null, notes: '' },
  { igdb_id: -7, status: 'backlog', hours: 0, rating: null, notes: '' },
  { igdb_id: -4, status: 'wishlist', hours: 0, rating: null, notes: '' },
]

export const MEMORIES = [
  'Durante a semana joga pouco, em sessões de até uma hora.',
  'Prefere histórias fortes e mundos compactos a mapas enormes.',
]

export const PURCHASES: { igdb_id: number; kind: PurchaseKind; cents: number; monthsAgo: number }[] = [
  { igdb_id: -1, kind: 'game', cents: 4749, monthsAgo: 0 },
  { igdb_id: -9, kind: 'game', cents: 3799, monthsAgo: 0 },
  { igdb_id: -6, kind: 'game', cents: 2999, monthsAgo: 1 },
  { igdb_id: -2, kind: 'game', cents: 4490, monthsAgo: 3 },
  { igdb_id: -2, kind: 'dlc', cents: 2990, monthsAgo: 2 },
  { igdb_id: -3, kind: 'game', cents: 1029, monthsAgo: 5 },
]
