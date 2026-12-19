<script setup lang="ts">
import { Brain, Info, LoaderCircle, Play, RefreshCw } from '@lucide/vue'
import { computed, ref } from 'vue'
import type { Recommendation } from '@/api/types'
import DevModeToggle from '@/components/dev/DevModeToggle.vue'
import { useDevMode } from '@/composables/useDevMode'
import { useGameModal } from '@/composables/useGameModal'
import { usePlayNext } from '@/composables/usePlayNext'
import { formatHours } from '@/lib/format'
import { hoursToBeat } from '@/lib/status'
import PlayNextTracePanel from './PlayNextTracePanel.vue'

const props = defineProps<{ recommendation: Recommendation }>()

const { asking, error, exhausted, accept, reject, startOver, reset } = usePlayNext()
const { openGame } = useGameModal()
const { devMode } = useDevMode()

const accepting = ref(false)
const trace = computed(() => (devMode.value ? props.recommendation.trace : null))

const meta = computed(() => {
  const { platform, genres } = props.recommendation.game
  const toBeat = hoursToBeat(props.recommendation.game)
  return [
    platform,
    genres.slice(0, 2).join(', '),
    toBeat && `${formatHours(toBeat)} para zerar`,
  ]
    .filter(Boolean)
    .join(' · ')
})

async function onAccept() {
  accepting.value = true
  await accept()
  accepting.value = false
}
</script>

<template>
  <div>
    <div class="suggestion" :class="{ traced: trace }">
      <h1>{{ recommendation.game.title }}</h1>
      <p class="meta">{{ meta }}</p>
      <p class="reason">{{ recommendation.reason }}</p>

      <div
        v-if="recommendation.based_on.games.length || recommendation.based_on.memories.length"
        class="based-on"
      >
        <p>Baseado em</p>
        <ul>
          <li v-for="memory in recommendation.based_on.memories" :key="memory.id">
            <RouterLink to="/memorias" class="chip" :title="memory.content">
              <Brain aria-hidden="true" /> <span>{{ memory.content }}</span>
            </RouterLink>
          </li>
          <li v-for="game in recommendation.based_on.games" :key="game.id">
            <button type="button" class="chip" @click="openGame(game.id)">
              <span>{{ game.title }}</span>
            </button>
          </li>
        </ul>
      </div>
      <p v-if="recommendation.source === 'rules'" class="source">
        Escolha feita pelos dados da biblioteca, sem IA.
      </p>

      <div class="actions">
        <button
          type="button"
          class="btn btn--primary"
          :disabled="asking || accepting"
          @click="onAccept"
        >
          <Play aria-hidden="true" /> Vou jogar
        </button>
        <button type="button" class="btn" :disabled="asking || accepting" @click="reject">
          <LoaderCircle v-if="asking" class="spin" aria-hidden="true" />
          <RefreshCw v-else aria-hidden="true" />
          {{ asking ? 'Escolhendo…' : 'Outra sugestão' }}
        </button>
        <button type="button" class="btn" @click="openGame(recommendation.game.id)">
          <Info aria-hidden="true" /> Detalhes
        </button>
      </div>
      <p v-if="exhausted" class="notice" role="alert">
        Você já viu todas as opções para hoje.
        <button type="button" @click="startOver">Começar de novo</button>
      </p>
      <p v-else-if="error" class="notice form-error" role="alert">{{ error }}</p>
      <div class="more">
        <button type="button" class="change" :disabled="asking" @click="reset">
          Mudar tempo ou clima
        </button>
        <DevModeToggle />
      </div>
    </div>
    <!-- Fora da região viva do hero: abrir o painel não deve ler a tabela inteira. -->
    <PlayNextTracePanel v-if="trace" :trace="trace" aria-live="off" />
  </div>
</template>

<style scoped>
/* O painel abre para baixo, sem empurrar a sugestão para cima. 36px é a linha do resumo. */
.traced {
  display: flex;
  flex-direction: column;
  justify-content: flex-end;
  min-height: calc(var(--hero-space) - 36px);
}

h1 {
  font-size: clamp(2.25rem, 5vw, 4.25rem);
  font-weight: 850;
  font-stretch: 112%;
  letter-spacing: -0.03em;
  line-height: 1;
  overflow-wrap: anywhere;
}

.meta {
  margin-top: 14px;
  color: #cfd2d6;
}

.reason {
  max-width: 54ch;
  margin-top: 16px;
  font-size: 1.125rem;
  line-height: 1.55;
}

.based-on {
  margin-top: 20px;
}

.based-on p {
  margin-bottom: 8px;
  font-size: 0.9375rem;
  font-weight: 600;
}

.based-on ul {
  display: flex;
  flex-wrap: wrap;
  gap: 8px;
}

.based-on li {
  max-width: 100%;
}

.based-on .chip {
  max-width: min(100%, 340px);
  background: rgb(var(--bg-rgb) / 0.6);
}

.based-on .chip svg {
  flex: none;
}

.based-on .chip span {
  overflow: hidden;
  text-overflow: ellipsis;
}

.source {
  margin-top: 14px;
  color: #cfd2d6;
  font-size: 0.9375rem;
}

.actions {
  display: flex;
  flex-wrap: wrap;
  gap: 10px;
  margin-top: 26px;
}

.actions .btn {
  min-height: 50px;
}

.notice {
  margin-top: 14px;
}

.notice button,
.change {
  min-height: 44px;
  text-decoration: underline;
  text-underline-offset: 4px;
}

.more {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  justify-content: space-between;
  gap: 4px 8px;
  margin-top: 8px;
}

.change {
  color: #cfd2d6;
}

.change:hover {
  color: var(--text);
}

@media (max-width: 767px) {
  .actions .btn--primary {
    width: 100%;
  }

  .actions .btn:not(.btn--primary) {
    flex: 1 1 auto;
    white-space: nowrap;
  }
}
</style>
