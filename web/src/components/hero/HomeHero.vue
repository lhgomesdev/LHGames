<script setup lang="ts">
import { computed } from 'vue'
import type { Game } from '@/api/types'
import GameArt from '@/components/game/GameArt.vue'
import { useGameModal } from '@/composables/useGameModal'
import { usePlayNext } from '@/composables/usePlayNext'
import { statusLabel } from '@/lib/status'
import PlayNextForm from './PlayNextForm.vue'
import PlayNextResult from './PlayNextResult.vue'

const props = defineProps<{ featured: Game }>()

const { recommendation } = usePlayNext()
const { openGame } = useGameModal()

const shown = computed(() => recommendation.value?.game ?? props.featured)
</script>

<template>
  <section class="hero" aria-label="O que jogo hoje?">
    <Transition name="art">
      <div :key="shown.id" class="art">
        <GameArt
          :title="shown.title"
          :cover-url="shown.cover_url"
          :backdrop-url="shown.backdrop_url"
          variant="wide"
        />
      </div>
    </Transition>
    <div class="content" aria-live="polite">
      <PlayNextResult v-if="recommendation" :recommendation="recommendation" />
      <PlayNextForm v-else />
    </div>
    <button v-if="!recommendation" type="button" class="featured" @click="openGame(featured.id)">
      <span>{{ statusLabel(featured.status) }}</span>
      {{ featured.title }}
    </button>
  </section>
</template>

<style scoped>
.hero {
  --hero-height: min(86vh, 860px);
  /* Altura livre para o conteúdo, descontados os espaços de cima e de baixo. */
  --hero-space: calc(var(--hero-height) - var(--nav-height) - 136px);

  position: relative;
  display: flex;
  align-items: flex-end;
  min-height: var(--hero-height);
  padding: calc(var(--nav-height) + 40px) var(--gutter) 96px;
  overflow: hidden;
}

.art {
  position: absolute;
  inset: 0 0 auto;
  /* Altura própria: a imagem não estica quando o painel do modo dev aumenta o hero. */
  height: var(--hero-height);
}

/* Escurece a esquerda, onde fica o texto, e funde a base com as fileiras. */
.art::after {
  position: absolute;
  /* Sobra 1px para a imagem não vazar numa linha fina quando a altura é fracionária. */
  inset: 0 -1px -1px 0;
  background:
    linear-gradient(transparent 55%, var(--bg) 96%),
    linear-gradient(
      90deg,
      rgb(var(--bg-rgb) / 0.95) 8%,
      rgb(var(--bg-rgb) / 0.8) 38%,
      rgb(var(--bg-rgb) / 0.12) 72%
    );
  content: '';
}

.art-enter-active,
.art-leave-active {
  transition: opacity 0.5s;
}

.art-enter-from,
.art-leave-to {
  opacity: 0;
}

.content {
  position: relative;
  width: min(100%, 620px);
}

.featured {
  position: absolute;
  right: 0;
  bottom: 96px;
  max-width: 34vw;
  padding: 10px var(--gutter) 10px 16px;
  border-left: 3px solid var(--accent);
  background: rgb(var(--bg-rgb) / 0.78);
  font-size: 1.0625rem;
  font-weight: 700;
  line-height: 1.25;
  text-align: left;
}

.featured:hover {
  background: var(--bg);
}

.featured span {
  display: block;
  color: #cfd2d6;
  font-size: 0.875rem;
  font-weight: 500;
}

@media (max-width: 1023px) {
  .hero {
    --hero-space: 0px;

    min-height: 0;
    padding-top: calc(var(--nav-height) + 150px);
    padding-bottom: 40px;
  }

  .art {
    bottom: auto;
    height: 380px;
  }

  .art::after {
    background: linear-gradient(rgb(var(--bg-rgb) / 0.1) 20%, rgb(var(--bg-rgb) / 0.72) 55%, var(--bg) 98%);
  }

  .featured {
    top: calc(var(--nav-height) + 20px);
    bottom: auto;
    max-width: 75vw;
    font-size: 0.9375rem;
  }
}
</style>
