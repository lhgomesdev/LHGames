<script setup lang="ts">
import { computed } from 'vue'
import type { Game } from '@/api/types'
import GameArt from '@/components/game/GameArt.vue'
import StarRating from '@/components/ui/StarRating.vue'
import { formatHours } from '@/lib/format'
import { hoursToBeat } from '@/lib/status'
import { useSwipe } from './useSwipe'
import { SWIPES, type Direction, type Verdict } from './verdicts'

/** `verdict` carimba o cartão quando a escolha vem de um botão ou do teclado. */
const props = defineProps<{ game: Game; depth: number; verdict: Verdict | null }>()
const emit = defineEmits<{ swipe: [direction: Direction] }>()

const { offset, dragging, direction, strength, handlers } = useSwipe((swiped) =>
  emit('swipe', swiped),
)

const stamp = computed(() => props.verdict ?? (direction.value && SWIPES[direction.value]))
const stampOpacity = computed(() => (props.verdict ? 1 : strength.value))

const transform = computed(() =>
  props.depth === 0
    ? `translate(${offset.x}px, ${offset.y}px) rotate(${offset.x * 0.05}deg)`
    : `translateY(${props.depth * 9}px) scale(${1 - props.depth * 0.05})`,
)

const origin = computed(() =>
  [props.game.release_year, props.game.genres.slice(0, 2).join(', ')].filter(Boolean).join(' · '),
)
const hours = computed(() => {
  const { hours_played } = props.game
  const toBeat = hoursToBeat(props.game)
  return [
    hours_played > 0 ? `${formatHours(hours_played)} jogadas` : 'Sem horas registradas',
    toBeat && `${formatHours(toBeat)} para zerar`,
  ]
    .filter(Boolean)
    .join(' · ')
})
</script>

<template>
  <article
    class="card"
    :class="{ dragging, behind: depth > 0, generated: !game.cover_url }"
    :style="{ transform }"
    v-on="depth === 0 ? handlers : {}"
    @dragstart.prevent
  >
    <div class="art">
      <GameArt :title="game.title" :cover-url="game.cover_url" variant="poster" />
    </div>
    <div class="info">
      <h2>{{ game.title }}</h2>
      <p v-if="origin">{{ origin }}</p>
      <p class="hours">{{ hours }}</p>
    </div>
    <div
      v-if="stamp"
      class="verdict"
      :class="stamp.tone"
      :style="{ opacity: stampOpacity }"
      aria-hidden="true"
    >
      <div class="stamp" :style="{ transform: `scale(${0.8 + stampOpacity * 0.2})` }">
        {{ stamp.label }}
        <StarRating v-if="stamp.rating" :model-value="stamp.rating" readonly />
      </div>
    </div>
  </article>
</template>

<style scoped>
.card {
  position: relative;
  height: 100%;
  overflow: hidden;
  border: 1px solid rgb(255 255 255 / 0.14);
  border-radius: 12px;
  background: var(--surface);
  box-shadow: 0 8px 24px rgb(0 0 0 / 0.45);
  cursor: grab;
  touch-action: none;
  transform-origin: bottom;
  transition: transform 0.4s cubic-bezier(0.3, 1.35, 0.5, 1);
  user-select: none;
  -webkit-touch-callout: none;
}

.dragging {
  cursor: grabbing;
  transition: none;
  will-change: transform;
}

.art {
  position: absolute;
  inset: 0;
}

/* O pôster gerado já traz o título escrito: a ficha fica abaixo dele, não por cima. */
.generated .art {
  bottom: 92px;
}

.info {
  position: absolute;
  right: 0;
  bottom: 0;
  left: 0;
  padding: 72px 16px 14px;
  background: linear-gradient(
    transparent,
    rgb(var(--bg-rgb) / 0.82) 45%,
    rgb(var(--bg-rgb) / 0.95)
  );
  font-size: 0.9375rem;
  line-height: 1.35;
  transition: opacity 0.2s;
}

/* Atrás só aparece a borda de baixo: sem a ficha escura, a cor da próxima capa se vê. */
.behind .info {
  opacity: 0;
}

.generated .info {
  padding-top: 12px;
  background: var(--surface);
}

h2 {
  display: -webkit-box;
  margin-bottom: 5px;
  overflow: hidden;
  font-size: 1.375rem;
  font-weight: 800;
  letter-spacing: -0.015em;
  -webkit-box-orient: vertical;
  -webkit-line-clamp: 2;
}

.generated h2 {
  -webkit-line-clamp: 1;
}

.info p {
  overflow: hidden;
  color: #d3d6da;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.info .hours {
  color: var(--text);
  font-weight: 600;
  white-space: normal;
}

.verdict {
  --tone: var(--accent);
  --ink: var(--accent-ink);

  position: absolute;
  inset: 0;
  display: grid;
  place-items: center;
  padding-inline: 18px;
  border-radius: inherit;
  background: rgb(var(--bg-rgb) / 0.35);
  box-shadow: inset 0 0 0 4px var(--tone);
}

/* O carimbo fica do lado que continua na tela enquanto o cartão sai. */
.like {
  justify-items: start;
}

.dislike {
  --tone: var(--danger);
  --ink: #2a0803;

  justify-items: end;
}

.love {
  --tone: var(--warning);
  --ink: #2b1d02;
}

.skip {
  --tone: var(--text);
  --ink: var(--bg);
}

.stamp {
  --star-size: 24px;
  --star-color: var(--ink);

  display: grid;
  justify-items: center;
  gap: 4px;
  margin-bottom: 25%;
  padding: 12px 20px;
  border-radius: 10px;
  background: var(--tone);
  color: var(--ink);
  font-size: 1.5rem;
  font-weight: 850;
  font-stretch: 112%;
  letter-spacing: -0.02em;
  line-height: 1.1;
}
</style>
