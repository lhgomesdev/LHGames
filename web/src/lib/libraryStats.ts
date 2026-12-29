import type { Game } from '@/api/types'
import { formatHours, formatNumber } from './format'

/** Resumo da biblioteca em frases curtas, para a tela Biblioteca e a barra de status. */
export function libraryStats(games: Game[]): string[] {
  const played = games.reduce((total, game) => total + game.hours_played, 0)
  const backlog = games
    .filter((game) => game.status === 'backlog')
    .reduce((total, game) => total + (game.hours_to_beat ?? 0), 0)
  const ratings = games.flatMap((game) => game.rating ?? [])
  const average = ratings.reduce((total, rating) => total + rating, 0) / ratings.length
  const stats = [`${games.length} ${games.length === 1 ? 'jogo' : 'jogos'}`, `${formatHours(played)} jogadas`]
  if (backlog > 0) stats.push(`${formatHours(backlog)} de backlog`)
  if (ratings.length > 0) {
    stats.push(`média de ${formatNumber(Math.round(average * 5) / 10)} estrelas`)
  }
  return stats
}
