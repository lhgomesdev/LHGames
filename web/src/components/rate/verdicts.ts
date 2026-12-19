import { starsLabel } from '@/components/ui/StarRating.vue'

export type Direction = 'left' | 'up' | 'right'

/** A opinião carimbada no cartão e o lado por onde ele sai. */
export interface Verdict {
  label: string
  rating: number | null
  tone: 'dislike' | 'love' | 'like' | 'skip'
  exit: Direction | 'down'
}

export const SWIPES: Record<Direction, Verdict & { rating: number }> = {
  left: { label: 'Não curti', rating: 3, tone: 'dislike', exit: 'left' },
  up: { label: 'Amei', rating: 10, tone: 'love', exit: 'up' },
  right: { label: 'Gostei', rating: 8, tone: 'like', exit: 'right' },
}

export const SKIP: Verdict = { label: 'Pular', rating: null, tone: 'skip', exit: 'down' }

/** Uma nota dada nas estrelas sai para o mesmo lado do gesto mais parecido. */
export function starsVerdict(rating: number): Verdict {
  const swipe = rating >= 9 ? SWIPES.up : rating >= 6 ? SWIPES.right : SWIPES.left
  return { ...swipe, rating, label: starsLabel(rating) }
}
