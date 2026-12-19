<script setup lang="ts">
import { computed, watch } from 'vue'
import type { Game } from '@/api/types'
import RateCard from './RateCard.vue'
import type { Direction, Verdict } from './verdicts'

const VISIBLE = 3
const PRELOADED = 4

/** `exit` é o lado por onde o cartão sai; ao desfazer (`returning`), é por onde ele volta. */
const props = defineProps<{
  games: Game[]
  verdict: Verdict | null
  exit: Verdict['exit']
  returning: boolean
}>()
const emit = defineEmits<{ swipe: [direction: Direction] }>()

const AWAY: Record<Verdict['exit'], string> = {
  left: 'translate(-110vw, 24px) rotate(-14deg)',
  right: 'translate(110vw, 24px) rotate(14deg)',
  up: 'translateY(-100vh)',
  down: 'translateY(35%) scale(0.85)',
}

const visible = computed(() => props.games.slice(0, VISIBLE))

watch(
  () => props.games.slice(VISIBLE, VISIBLE + PRELOADED),
  (upcoming) => {
    for (const { cover_url } of upcoming) if (cover_url) new Image().src = cover_url
  },
  { immediate: true },
)

function awayFrame(): Keyframe {
  const reducedMotion = matchMedia('(prefers-reduced-motion: reduce)').matches
  return reducedMotion ? { opacity: 0 } : { transform: AWAY[props.exit], opacity: 0 }
}

function play(el: Element, frames: Keyframe[], timing: KeyframeAnimationOptions, done: () => void) {
  const animation = el.animate(frames, { ...timing, fill: 'both' })
  animation.onfinish = () => {
    done()
    animation.cancel()
  }
}

function onLeave(el: Element, done: () => void) {
  const slot = el as HTMLElement
  slot.inert = true
  slot.style.zIndex = '10'
  const timing = { duration: 340, easing: 'cubic-bezier(0.4, 0, 0.7, 0.6)' }
  play(slot, [{ opacity: 1 }, awayFrame()], timing, done)
}

function onEnter(el: Element, done: () => void) {
  const isReturning = props.returning && (el as HTMLElement).dataset.depth === '0'
  const from = isReturning ? awayFrame() : { opacity: 0 }
  const timing = { duration: isReturning ? 380 : 200, easing: 'cubic-bezier(0.22, 1, 0.36, 1)' }
  play(el, [from, { opacity: 1 }], timing, done)
}
</script>

<template>
  <div class="stack">
    <TransitionGroup tag="div" class="deck" :css="false" @leave="onLeave" @enter="onEnter">
      <!-- A posição na pilha fica no cartão; este invólucro só entra e sai. -->
      <div
        v-for="(game, depth) in visible"
        :key="game.id"
        class="slot"
        :data-depth="depth"
        :style="{ zIndex: VISIBLE - depth }"
        :inert="depth > 0"
      >
        <RateCard
          :game="game"
          :depth="depth"
          :verdict="depth === 0 ? verdict : null"
          @swipe="emit('swipe', $event)"
        />
      </div>
    </TransitionGroup>
    <slot />
  </div>
</template>

<style scoped>
.stack {
  position: relative;
  z-index: 1;
  display: grid;
  justify-items: center;
  container-type: size;
}

/* O maior retângulo 3:4 que cabe, com folga embaixo para os cartões de trás aparecerem. */
.deck {
  position: relative;
  width: min(100cqw, (100cqh - 18px) * 0.75);
  height: min(100cqh - 18px, 100cqw / 0.75);
}

.slot {
  position: absolute;
  inset: 0;
}
</style>
