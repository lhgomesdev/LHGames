<script setup lang="ts">
import { computed } from 'vue'
import type { Game } from '@/api/types'
import AsciiArt from '@/components/game/AsciiArt.vue'
import { useAccent } from '@/composables/useAccent'
import { usePlayNext } from '@/composables/usePlayNext'
import NowPlaying from './NowPlaying.vue'
import PlayNextForm from './PlayNextForm.vue'
import PlayNextResult from './PlayNextResult.vue'

const props = defineProps<{ featured: Game }>()

const { recommendation } = usePlayNext()
const { setAccent } = useAccent()

const shown = computed(() => recommendation.value?.game ?? props.featured)
</script>

<template>
  <section class="hero" aria-label="O que jogo hoje?">
    <Transition name="art">
      <div :key="shown.id" class="art">
        <AsciiArt
          :title="shown.title"
          :src="shown.backdrop_url ?? shown.cover_url"
          @accent="setAccent"
        />
      </div>
    </Transition>
    <div class="content" aria-live="polite">
      <PlayNextResult v-if="recommendation" :recommendation="recommendation" />
      <PlayNextForm v-else />
    </div>
    <div class="now">
      <NowPlaying :game="shown" :suggested="Boolean(recommendation)" />
    </div>
  </section>
</template>

<style scoped>
.hero {
  --hero-height: min(86vh, 860px);
  /* Altura livre para o conteúdo, descontados os espaços de cima e de baixo. */
  --hero-space: calc(var(--hero-height) - var(--nav-height) - 136px);

  position: relative;
  display: flex;
  gap: 64px;
  align-items: flex-end;
  justify-content: space-between;
  min-height: var(--hero-height);
  padding: calc(var(--nav-height) + 40px) var(--gutter) 96px;
  overflow: hidden;
}

.art {
  position: absolute;
  inset: 0 0 auto;
  /* Altura própria: a imagem não estica quando o painel do modo dev aumenta o hero. */
  height: var(--hero-height);
  color: var(--accent);
  opacity: 0.22;
  /* Some atrás do formulário e na base, onde começam as fileiras. */
  mask: linear-gradient(90deg, rgb(0 0 0 / 0.35) 30%, black 65%), linear-gradient(black 60%, transparent);
  mask-composite: intersect;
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

.now {
  position: relative;
  flex: none;
  align-self: center;
  width: min(36vw, 480px);
}

@media (max-width: 1023px) {
  .hero {
    --hero-space: 0px;

    flex-direction: column-reverse;
    gap: 28px;
    align-items: stretch;
    min-height: 0;
    padding-top: calc(var(--nav-height) + 20px);
    padding-bottom: 40px;
  }

  .art {
    height: 420px;
    mask: linear-gradient(black, transparent);
  }

  .now {
    align-self: auto;
    width: 100%;
  }
}
</style>
