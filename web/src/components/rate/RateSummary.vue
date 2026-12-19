<script setup lang="ts">
import { RotateCcw, Shuffle, Star, Undo2 } from '@lucide/vue'
import { computed, onMounted, useTemplateRef } from 'vue'
import GameArt from '@/components/game/GameArt.vue'
import StarRating, { starsLabel } from '@/components/ui/StarRating.vue'
import { useLibrary } from '@/composables/useLibrary'
import { useRateDeck } from '@/composables/useRateDeck'
import { SWIPES } from './verdicts'

const MAX_FAVORITES = 4
const CHART_HEIGHT_PX = 100

const emit = defineEmits<{ undo: []; review: [] }>()
const { games } = useLibrary()
const { ratings, skips } = useRateDeck()

const heading = useTemplateRef('heading')
onMounted(() => heading.value?.focus())

const title = computed(() => {
  const count = ratings.value.length
  if (count === 0) return 'Nada avaliado desta vez'
  return count === 1 ? '1 jogo avaliado' : `${count} jogos avaliados`
})

const distribution = computed(() => {
  const counts = Array.from(
    { length: 10 },
    (_, index) => ratings.value.filter(({ rating }) => rating === index + 1).length,
  )
  const highest = Math.max(1, ...counts)
  return counts.map((count, index) => ({
    rating: index + 1,
    count,
    height: (count / highest) * CHART_HEIGHT_PX,
  }))
})

const favorites = computed(() =>
  ratings.value
    .filter(({ rating }) => rating >= SWIPES.right.rating)
    .sort((a, b) => b.rating - a.rating)
    .slice(0, MAX_FAVORITES)
    .flatMap(({ gameId, rating }) => {
      const game = games.value.find(({ id }) => id === gameId)
      return game ? { game, rating } : []
    }),
)
</script>

<template>
  <section class="summary" aria-labelledby="rate-summary">
    <h1 id="rate-summary" ref="heading" tabindex="-1" class="page-title">{{ title }}</h1>
    <p class="muted">
      {{
        ratings.length
          ? 'As próximas sugestões já levam essas notas em conta.'
          : 'Os jogos pulados continuam guardados para quando você quiser.'
      }}
    </p>

    <template v-if="ratings.length">
      <ul class="sr-only" aria-label="Distribuição das notas">
        <template v-for="{ rating, count } in distribution" :key="rating">
          <li v-if="count">{{ starsLabel(rating) }}: {{ count }}</li>
        </template>
      </ul>
      <div class="chart" aria-hidden="true">
        <span class="edge"><Star /></span>
        <div v-for="{ rating, count, height } in distribution" :key="rating" class="column">
          <span v-if="count">{{ count }}</span>
          <div class="bar" :style="{ height: `${height}px` }" />
        </div>
        <span class="edge"><Star v-for="star in 5" :key="star" /></span>
      </div>
    </template>

    <template v-if="favorites.length">
      <h2>Favoritos da rodada</h2>
      <ul class="favorites">
        <li v-for="{ game, rating } in favorites" :key="game.id">
          <div class="cover">
            <GameArt :title="game.title" :cover-url="game.cover_url" variant="poster" />
          </div>
          <p>{{ game.title }}</p>
          <StarRating :model-value="rating" readonly />
        </li>
      </ul>
    </template>

    <div class="actions">
      <RouterLink to="/" class="btn btn--primary">
        <Shuffle aria-hidden="true" /> O que jogo hoje?
      </RouterLink>
      <button v-if="skips.length" type="button" class="btn" @click="emit('review')">
        <RotateCcw aria-hidden="true" /> Rever pulados ({{ skips.length }})
      </button>
      <button type="button" class="btn btn--quiet" @click="emit('undo')">
        <Undo2 aria-hidden="true" /> Desfazer última
      </button>
    </div>
  </section>
</template>

<style scoped>
.summary {
  width: 100%;
  max-width: 560px;
  margin-inline: auto;
}

h1 {
  margin-bottom: 10px;
}

h1:focus {
  outline: none;
}

.chart {
  display: flex;
  align-items: flex-end;
  gap: 4px;
  margin-top: 28px;
}

.column {
  flex: 1;
  color: var(--text-muted);
  font-size: 0.875rem;
  font-variant-numeric: tabular-nums;
  text-align: center;
}

.bar {
  min-height: 3px;
  border-radius: 3px 3px 0 0;
  background: var(--accent);
  animation: grow 0.5s var(--ease-out) both;
  transform-origin: bottom;
}

@keyframes grow {
  from {
    transform: scaleY(0);
  }
}

.edge {
  display: flex;
  flex: none;
  color: var(--accent);
}

.edge svg {
  width: 13px;
  height: 13px;
  fill: currentcolor;
}

h2 {
  margin-top: 32px;
  font-size: 1.25rem;
  font-weight: 750;
}

.favorites {
  --star-size: 18px;

  display: grid;
  grid-template-columns: repeat(4, 1fr);
  gap: 12px;
  margin-top: 14px;
}

.favorites li {
  min-width: 0;
}

.cover {
  overflow: hidden;
  aspect-ratio: 3 / 4;
  border-radius: var(--radius);
}

.favorites p {
  margin-block: 8px 2px;
  overflow: hidden;
  font-size: 0.875rem;
  font-weight: 600;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.actions {
  display: flex;
  flex-wrap: wrap;
  gap: 10px;
  margin-top: 32px;
}

@media (max-width: 479px) {
  .favorites {
    --star-size: 15px;

    gap: 8px;
  }

  .actions .btn {
    flex: 1 0 auto;
  }

  .actions .btn--primary {
    flex-basis: 100%;
  }
}
</style>
