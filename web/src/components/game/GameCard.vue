<script setup lang="ts">
import { Info, Medal, Play, Plus, Trophy } from '@lucide/vue'
import { computed } from 'vue'
import type { Game } from '@/api/types'
import { starsLabel } from '@/components/ui/StarRating.vue'
import { useGameModal } from '@/composables/useGameModal'
import { useLibrary } from '@/composables/useLibrary'
import { formatHours } from '@/lib/format'
import { hoursToBeat } from '@/lib/status'
import GameArt from './GameArt.vue'

const props = defineProps<{ game: Game; variant: 'poster' | 'wide' }>()

const { openGame } = useGameModal()
const { updateGame } = useLibrary()

const isPlaying = computed(() => props.game.status === 'playing')
/** Em uso agora: o que importa são as horas jogadas, não as que faltam. */
const isActive = computed(() => isPlaying.value || props.game.status === 'endless')
const toBeat = computed(() => hoursToBeat(props.game))

const meta = computed(() => {
  const { platform, hours_played, rating } = props.game
  return [
    platform,
    isActive.value || !toBeat.value ? null : `${formatHours(toBeat.value)} para zerar`,
    isActive.value ? `${formatHours(hours_played)} jogadas` : null,
    rating ? starsLabel(rating) : null,
  ]
    .filter(Boolean)
    .join(' · ')
})

const progress = computed(() =>
  toBeat.value ? Math.min(1, props.game.hours_played / toBeat.value) : null,
)

const isComplete = computed(() => {
  const { achievements } = props.game
  return achievements !== null && achievements.unlocked >= achievements.total
})
</script>

<template>
  <article class="card" :class="variant">
    <div class="frame">
      <GameArt
        :title="game.title"
        :cover-url="game.cover_url"
        :backdrop-url="game.backdrop_url"
        :variant="variant"
      />
      <button
        type="button"
        class="open"
        :aria-label="`${game.title}: ver detalhes`"
        @click="openGame(game.id)"
      />
      <span v-if="isComplete" class="complete" role="img" aria-label="Todas as conquistas">
        <Medal aria-hidden="true" />
      </span>
      <div class="overlay">
        <p class="title">{{ game.title }}</p>
        <p class="meta">{{ meta }}</p>
        <div class="actions">
          <template v-if="isActive">
            <button
              type="button"
              class="quick quick--main"
              :aria-label="`Somar 1 hora em ${game.title}`"
              @click="updateGame(game.id, { hours_played: game.hours_played + 1 })"
            >
              <Plus aria-hidden="true" /> 1 h
            </button>
            <button
              v-if="isPlaying"
              type="button"
              class="quick"
              :aria-label="`Marcar ${game.title} como zerado`"
              title="Zerei"
              @click="updateGame(game.id, { status: 'finished' })"
            >
              <Trophy aria-hidden="true" />
            </button>
          </template>
          <button
            v-else
            type="button"
            class="quick quick--main"
            :aria-label="`Jogar ${game.title}`"
            @click="updateGame(game.id, { status: 'playing' })"
          >
            <Play aria-hidden="true" /> Jogar
          </button>
          <button
            type="button"
            class="quick"
            :aria-label="`Detalhes de ${game.title}`"
            title="Detalhes"
            @click="openGame(game.id)"
          >
            <Info aria-hidden="true" />
          </button>
        </div>
      </div>
    </div>
    <div v-if="variant === 'wide'" class="caption" aria-hidden="true">
      <div v-if="progress !== null" class="progress">
        <span :style="{ width: `${progress * 100}%` }" />
      </div>
      <p class="title">{{ game.title }}</p>
      <p class="meta">
        {{ formatHours(game.hours_played) }}
        <template v-if="toBeat"> de {{ formatHours(toBeat) }}</template>
        · {{ game.platform }}
      </p>
    </div>
  </article>
</template>

<style scoped>
.frame {
  position: relative;
  overflow: hidden;
  border: 1px solid var(--line);
  container-type: inline-size;
}

.poster .frame {
  aspect-ratio: 3 / 4;
}

.wide .frame {
  aspect-ratio: 16 / 9;
}

.open {
  position: absolute;
  z-index: 1;
  inset: 0;
  width: 100%;
}

.open:focus-visible {
  outline-offset: -3px;
  outline-width: 3px;
}

.complete {
  position: absolute;
  top: 6px;
  right: 6px;
  display: grid;
  place-items: center;
  width: 26px;
  height: 26px;
  background: rgb(var(--bg-rgb) / 0.78);
  color: var(--accent);
}

.complete svg {
  width: 15px;
  height: 15px;
}

.overlay {
  position: absolute;
  z-index: 2;
  right: 0;
  bottom: 0;
  left: 0;
  padding: 10px;
  border-top: 1px solid var(--accent);
  background: rgb(var(--bg-rgb) / 0.92);
  opacity: 0;
  pointer-events: none;
  transition: opacity 0.2s;
}

.title {
  font-weight: 700;
  line-height: 1.2;
}

.overlay .title {
  display: -webkit-box;
  overflow: hidden;
  font-size: 0.9375rem;
  -webkit-box-orient: vertical;
  -webkit-line-clamp: 2;
}

.meta {
  margin-top: 3px;
  color: var(--text-muted);
  font-size: 0.8125rem;
  line-height: 1.35;
}

.overlay .meta {
  color: var(--text-muted);
}

.actions {
  display: flex;
  gap: 6px;
  margin-top: 10px;
}

.quick {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  gap: 5px;
  min-width: 36px;
  height: 36px;
  border: 1px solid var(--line-strong);
  background: var(--bg);
  font-size: 0.875rem;
  font-weight: 700;
}

.quick svg {
  width: 16px;
  height: 16px;
}

.quick:hover {
  background: var(--surface-raised);
}

.quick--main {
  padding-inline: 12px 14px;
  background: var(--text);
  color: var(--bg);
}

.quick--main:hover {
  background: var(--accent);
}

.card:has(:focus-visible) .overlay {
  opacity: 1;
  pointer-events: auto;
}

/* No toque não existe hover: tocar no cartão abre os detalhes, que têm as mesmas ações. */
@media (hover: hover) {
  .card:hover .frame {
    border-color: var(--accent);
  }

  .card:hover .overlay {
    opacity: 1;
    pointer-events: auto;
  }
}

.caption {
  margin-top: 10px;
}

.caption .title {
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.progress {
  height: 3px;
  margin-bottom: 10px;
  overflow: hidden;
  background: var(--line);
}

.progress span {
  display: block;
  height: 100%;
  background: var(--accent);
}
</style>
