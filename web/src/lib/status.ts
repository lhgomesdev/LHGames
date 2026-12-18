import { Bookmark, CircleX, Layers, Pause, Play, Trophy } from '@lucide/vue'
import type { Component } from 'vue'
import type { GameStatus } from '@/api/types'

export const STATUSES: { value: GameStatus; label: string; icon: Component }[] = [
  { value: 'playing', label: 'Jogando', icon: Play },
  { value: 'backlog', label: 'Backlog', icon: Layers },
  { value: 'wishlist', label: 'Lista de desejos', icon: Bookmark },
  { value: 'paused', label: 'Pausado', icon: Pause },
  { value: 'finished', label: 'Zerado', icon: Trophy },
  { value: 'dropped', label: 'Largado', icon: CircleX },
]

export const statusLabel = (status: GameStatus) =>
  STATUSES.find(({ value }) => value === status)?.label ?? status

export const isGameStatus = (value: unknown): value is GameStatus =>
  STATUSES.some((status) => status.value === value)
