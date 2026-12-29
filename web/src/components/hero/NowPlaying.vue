<script setup lang="ts">
import { computed } from 'vue'
import type { Game } from '@/api/types'
import GameArt from '@/components/game/GameArt.vue'
import { starsLabel } from '@/components/ui/StarRating.vue'
import { useGameModal } from '@/composables/useGameModal'
import { formatHours } from '@/lib/format'
import { hoursToBeat, statusLabel } from '@/lib/status'

const props = defineProps<{ game: Game; suggested: boolean }>()

const BAR_LENGTH = 16

const { openGame } = useGameModal()

const badge = computed(() => (props.suggested ? 'sugestão' : statusLabel(props.game.status)))
const toBeat = computed(() => hoursToBeat(props.game))
const bar = computed(() => {
  if (!toBeat.value) return null
  const done = Math.min(1, props.game.hours_played / toBeat.value)
  const filled = Math.round(done * BAR_LENGTH)
  return { filled: '#'.repeat(filled), empty: '.'.repeat(BAR_LENGTH - filled) }
})
const total = computed(() => {
  if (props.game.status === 'endless') return 'sem fim'
  return toBeat.value ? formatHours(toBeat.value) : '?'
})
</script>

<template>
  <button type="button" class="now" @click="openGame(game.id)">
    <span class="cover">
      <GameArt
        :title="game.title"
        :cover-url="game.cover_url"
        :backdrop-url="game.backdrop_url"
        variant="wide"
      />
      <span class="badge"><span aria-hidden="true">● </span>{{ badge }}</span>
    </span>
    <span class="code">
      <span class="name">
        <span class="mark" aria-hidden="true">= </span>{{ game.title }}
        <span v-if="game.release_year" class="comment year">{{ game.release_year }}</span>
      </span>
      <span class="line">
        <span class="key">horas:</span
        ><span v-if="bar" class="bar" aria-hidden="true"
          >[<b>{{ bar.filled }}</b><span class="comment">{{ bar.empty }}</span>] </span
        >{{ formatHours(game.hours_played) }} / {{ total }}
      </span>
      <span class="line">
        <span class="key">nota:</span
        ><template v-if="game.rating">{{ starsLabel(game.rating) }}</template
        ><template v-else>? <span class="comment year">ainda sem nota</span></template>
      </span>
      <span class="line extra"><span class="key">em:</span>{{ game.platform }}</span>
    </span>
  </button>
</template>

<style scoped>
.now {
  display: grid;
  gap: 10px;
  width: 100%;
  text-align: left;
}

.cover {
  position: relative;
  display: block;
  overflow: hidden;
  aspect-ratio: 16 / 9;
  border: 2px solid var(--accent);
}

.badge {
  position: absolute;
  top: 0;
  left: 0;
  padding: 4px 10px;
  background: var(--accent);
  color: var(--accent-ink);
  font-size: 0.8125rem;
  font-weight: 700;
  text-transform: uppercase;
}

.code {
  display: grid;
  gap: 4px;
  min-width: 0;
  padding: 12px 14px;
  border: 1px solid var(--line);
  background: var(--bg);
}

.name {
  font-size: 1.125rem;
  font-weight: 700;
  line-height: 1.3;
}

.mark,
.key,
b {
  color: var(--accent);
}

.key {
  display: inline-block;
  min-width: 7ch;
}

.comment {
  color: var(--text-muted);
  font-weight: 400;
}

.year::before {
  content: '// ' / '';
}

.now:hover .name {
  text-decoration: underline;
  text-underline-offset: 4px;
}

@media (max-width: 1023px) {
  .now {
    grid-template-columns: minmax(120px, 34%) 1fr;
    align-items: center;
    gap: 14px;
  }

  .badge {
    padding: 2px 6px;
  }

  .code {
    font-size: 0.875rem;
  }

  .name {
    font-size: 1rem;
  }
}

@media (max-width: 479px) {
  .extra,
  .bar {
    display: none;
  }
}
</style>
