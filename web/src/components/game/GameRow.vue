<script setup lang="ts">
import { ChevronLeft, ChevronRight } from '@lucide/vue'
import { onMounted, onUnmounted, ref, useId, useTemplateRef, watch } from 'vue'
import type { Game } from '@/api/types'
import GameCard from './GameCard.vue'

const props = withDefaults(
  defineProps<{ title: string; games: Game[]; variant?: 'poster' | 'wide' }>(),
  { variant: 'poster' },
)

const titleId = useId()
const track = useTemplateRef('track')
const canGoBack = ref(false)
const canGoForward = ref(false)

function measure() {
  const el = track.value
  if (!el) return
  canGoBack.value = el.scrollLeft > 4
  canGoForward.value = el.scrollLeft + el.clientWidth < el.scrollWidth - 4
}

function page(direction: 1 | -1) {
  track.value?.scrollBy({ left: direction * track.value.clientWidth * 0.85, behavior: 'smooth' })
}

const resizeObserver = new ResizeObserver(measure)
onMounted(() => track.value && resizeObserver.observe(track.value))
onUnmounted(() => resizeObserver.disconnect())
watch(() => props.games.length, measure, { flush: 'post' })
</script>

<template>
  <section class="row" :aria-labelledby="titleId">
    <h2 :id="titleId">
      {{ title }} <span class="count">{{ games.length }}</span>
    </h2>
    <div class="viewport">
      <ul ref="track" :class="variant" @scroll.passive="measure">
        <li v-for="game in games" :key="game.id">
          <GameCard :game="game" :variant="variant" />
        </li>
      </ul>
      <button
        v-show="canGoBack"
        type="button"
        class="arrow arrow--back"
        :aria-label="`Voltar em ${title}`"
        @click="page(-1)"
      >
        <ChevronLeft aria-hidden="true" />
      </button>
      <button
        v-show="canGoForward"
        type="button"
        class="arrow arrow--forward"
        :aria-label="`Avançar em ${title}`"
        @click="page(1)"
      >
        <ChevronRight aria-hidden="true" />
      </button>
    </div>
  </section>
</template>

<style scoped>
h2 {
  padding-inline: var(--gutter);
  font-size: 1.125rem;
  font-weight: 750;
}

.count {
  margin-left: 4px;
  color: var(--text-muted);
  font-size: 0.9375rem;
  font-weight: 400;
}

h2::before {
  color: var(--accent);
  content: '= ' / '';
}

.count::before {
  content: '// ' / '';
}

.viewport {
  position: relative;
}

/* A folga vertical dá espaço para o cartão crescer sem ser cortado pela rolagem. */
ul {
  --card: clamp(124px, 12.6vw, 208px);

  display: flex;
  gap: 10px;
  padding: 14px var(--gutter) 34px;
  overflow: auto hidden;
  scroll-padding-inline: var(--gutter);
  scroll-snap-type: x proximity;
  scrollbar-width: none;
}

ul.wide {
  --card: clamp(250px, 23vw, 380px);

  gap: 14px;
}

li {
  flex: none;
  width: var(--card);
  scroll-snap-align: start;
}

.arrow {
  position: absolute;
  z-index: 4;
  top: 14px;
  bottom: 34px;
  display: none;
  place-items: center;
  width: var(--gutter);
  background: rgb(var(--bg-rgb) / 0.85);
  opacity: 0;
  transition: opacity 0.2s;
}

.arrow svg {
  width: 30px;
  height: 30px;
  transition: scale 0.2s;
}

.arrow:hover svg {
  scale: 1.25;
}

.arrow:focus-visible {
  opacity: 1;
  outline-offset: -4px;
}

.arrow--back {
  left: 0;
}

.arrow--forward {
  right: 0;
}

@media (hover: hover) and (min-width: 768px) {
  .arrow {
    display: grid;
  }

  .row:hover .arrow {
    opacity: 1;
  }
}
</style>
