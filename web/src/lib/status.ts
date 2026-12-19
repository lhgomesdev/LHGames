import {
  Bookmark,
  CircleX,
  Infinity as InfinityIcon,
  Layers,
  Pause,
  Play,
  Trophy,
} from '@lucide/vue'
import type { Component } from 'vue'
import type { Game, GameStatus } from '@/api/types'

export const STATUSES: { value: GameStatus; label: string; icon: Component }[] = [
  { value: 'playing', label: 'Jogando', icon: Play },
  { value: 'backlog', label: 'Backlog', icon: Layers },
  { value: 'wishlist', label: 'Lista de desejos', icon: Bookmark },
  { value: 'paused', label: 'Pausado', icon: Pause },
  { value: 'endless', label: 'Sem fim', icon: InfinityIcon },
  { value: 'finished', label: 'Zerado', icon: Trophy },
  { value: 'dropped', label: 'Largado', icon: CircleX },
]

export const statusLabel = (status: GameStatus) =>
  STATUSES.find(({ value }) => value === status)?.label ?? status

/** Tempo para zerar, que não faz sentido em jogo sem fim. */
export const hoursToBeat = ({ status, hours_to_beat }: Game) =>
  status === 'endless' ? null : hours_to_beat

export const isGameStatus = (value: unknown): value is GameStatus =>
  STATUSES.some((status) => status.value === value)
