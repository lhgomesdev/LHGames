<script setup lang="ts">
import { Download, MessageCircle, Plus } from '@lucide/vue'
import { computed } from 'vue'
import type { Game, GameStatus } from '@/api/types'
import GameRow from '@/components/game/GameRow.vue'
import HomeHero from '@/components/hero/HomeHero.vue'
import RateInvite from '@/components/rate/RateInvite.vue'
import StateMessage from '@/components/ui/StateMessage.vue'
import { useAddGame } from '@/composables/useAddGame'
import { useLibrary } from '@/composables/useLibrary'
import { useSteamImport } from '@/composables/useSteamImport'

const QUICK_FINISH_HOURS = 12

const { games, state, error, ensureLoaded, refresh } = useLibrary()
const { openAddGame } = useAddGame()
const { isAvailable, openSteamImport } = useSteamImport()

const withStatus = (...statuses: GameStatus[]) =>
  games.value.filter((game) => statuses.includes(game.status))

const rows = computed(() => {
  const backlog = withStatus('backlog')
  return [
    { title: 'Continuar jogando', games: withStatus('playing'), variant: 'wide' as const },
    { title: 'Backlog', games: backlog },
    {
      title: 'Dá pra zerar rápido',
      games: backlog
        .filter((game) => game.hours_to_beat !== null && game.hours_to_beat <= QUICK_FINISH_HOURS)
        .sort((a, b) => a.hours_to_beat! - b.hours_to_beat!),
    },
    { title: 'Sem fim', games: withStatus('endless') },
    { title: 'Lista de desejos', games: withStatus('wishlist') },
    { title: 'Zerados', games: withStatus('finished') },
    { title: 'Pausados e largados', games: withStatus('paused', 'dropped') },
  ].filter((row) => row.games.length > 0)
})

const featured = computed<Game | undefined>(() => {
  const candidates = [withStatus('playing'), withStatus('backlog'), games.value]
  const pool = candidates.find((list) => list.length > 0) ?? []
  return pool.find((game) => game.backdrop_url) ?? pool[0]
})

void ensureLoaded()
</script>

<template>
  <template v-if="featured">
    <HomeHero :featured="featured" />
    <div class="rows">
      <RateInvite />
      <GameRow v-for="row in rows" :key="row.title" v-bind="row" />
    </div>
  </template>

  <div v-else-if="state === 'loading'" class="loading" aria-busy="true">
    <p class="sr-only" role="status">Carregando a biblioteca</p>
    <div class="skeleton title" />
    <div class="skeleton line" />
    <div class="posters">
      <div v-for="index in 8" :key="index" class="skeleton" />
    </div>
  </div>

  <div v-else class="page">
    <StateMessage
      v-if="state === 'error'"
      title="A biblioteca não carregou"
      :message="error"
      :retry="refresh"
    />
    <StateMessage
      v-else
      title="Sua biblioteca começa aqui"
      message="Adicione os jogos que você tem, quer ter ou já zerou. Dá para buscar um por um ou contar para o chat, que monta a lista para você aprovar."
    >
      <button type="button" class="btn btn--primary" @click="openAddGame">
        <Plus aria-hidden="true" /> Adicionar um jogo
      </button>
      <button v-if="isAvailable" type="button" class="btn" @click="openSteamImport">
        <Download aria-hidden="true" /> Importar da Steam
      </button>
      <RouterLink to="/chat" class="btn">
        <MessageCircle aria-hidden="true" /> Contar no chat
      </RouterLink>
    </StateMessage>
  </div>
</template>

<style scoped>
.rows {
  position: relative;
  display: grid;
  gap: 4px;
  margin-top: -56px;
  padding-bottom: 48px;
}

.rows > * {
  min-width: 0;
}

.loading {
  display: grid;
  align-content: end;
  gap: 20px;
  min-height: 100vh;
  padding: 0 var(--gutter) 40px;
  overflow: hidden;
}

.title {
  width: min(560px, 80%);
  height: 72px;
}

.line {
  width: min(400px, 60%);
  height: 24px;
}

.posters {
  display: flex;
  gap: 10px;
  margin-top: 80px;
}

.posters .skeleton {
  flex: none;
  width: clamp(124px, 12.6vw, 208px);
  aspect-ratio: 3 / 4;
}

@media (max-width: 1023px) {
  .rows {
    margin-top: 0;
  }
}
</style>
