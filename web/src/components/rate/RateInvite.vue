<script setup lang="ts">
import { X } from '@lucide/vue'
import { computed, ref } from 'vue'
import GameArt from '@/components/game/GameArt.vue'
import { useRateDeck } from '@/composables/useRateDeck'

const MIN_GAMES = 5
const DISMISSED_KEY = 'lhgames:avaliar:convite'

const { neverSkipped } = useRateDeck()

/** Dispensado, o convite só volta quando houver mais jogos sem nota do que havia. */
const dismissedCount = ref(Number(localStorage.getItem(DISMISSED_KEY)) || 0)
const count = computed(() => neverSkipped.value.length)
const isVisible = computed(() => count.value >= MIN_GAMES && count.value > dismissedCount.value)

function dismiss() {
  dismissedCount.value = count.value
  localStorage.setItem(DISMISSED_KEY, String(count.value))
}
</script>

<template>
  <section v-if="isVisible" class="invite" aria-labelledby="rate-invite">
    <div class="covers" aria-hidden="true">
      <div v-for="game in neverSkipped.slice(0, 3)" :key="game.id">
        <GameArt :title="game.title" :cover-url="game.cover_url" variant="poster" />
      </div>
    </div>
    <div class="text">
      <h2 id="rate-invite">{{ count }} jogos esperando sua nota</h2>
      <p>Deslize os cartões e diga o que achou. Cada nota melhora as sugestões.</p>
    </div>
    <RouterLink to="/avaliar" class="btn btn--primary">Avaliar agora</RouterLink>
    <button
      type="button"
      class="icon-btn"
      aria-label="Dispensar o convite para avaliar"
      title="Agora não"
      @click="dismiss"
    >
      <X aria-hidden="true" />
    </button>
  </section>
</template>

<style scoped>
.invite {
  position: relative;
  display: flex;
  align-items: center;
  gap: 24px;
  margin: 0 var(--gutter) 28px;
  padding: 16px 12px 16px 28px;
  border-radius: 12px;
  background: var(--surface-raised);
}

.covers {
  display: flex;
  flex: none;
}

.covers div {
  position: relative;
  width: 60px;
  aspect-ratio: 3 / 4;
  border-radius: 5px;
  box-shadow: 0 4px 12px rgb(0 0 0 / 0.4);
}

.covers > div {
  overflow: hidden;
}

.covers > div:nth-child(1) {
  rotate: -8deg;
}

.covers > div:nth-child(2) {
  z-index: 1;
  margin-inline: -18px;
}

.covers > div:nth-child(3) {
  rotate: 8deg;
}

.text {
  flex: 1;
}

h2 {
  font-size: 1.25rem;
  font-weight: 750;
}

p {
  margin-top: 6px;
  color: #c3c7cd;
}

.icon-btn:hover:not(:disabled) {
  background: var(--surface);
}

@media (max-width: 767px) {
  .invite {
    flex-wrap: wrap;
    gap: 16px;
    margin-top: 8px;
    padding: 16px;
  }

  .covers > div {
    width: 44px;
  }

  .covers > div:nth-child(2) {
    margin-inline: -22px;
  }

  .text {
    padding-right: 28px;
  }

  h2 {
    font-size: 1.0625rem;
  }

  p {
    font-size: 0.875rem;
  }

  .btn {
    width: 100%;
  }

  .icon-btn {
    position: absolute;
    top: 4px;
    right: 4px;
  }
}
</style>
