<script setup lang="ts">
import { computed } from 'vue'
import BaseDialog from '@/components/ui/BaseDialog.vue'
import StateMessage from '@/components/ui/StateMessage.vue'
import { useGameModal } from '@/composables/useGameModal'
import { useLibrary } from '@/composables/useLibrary'
import GameDetails from './GameDetails.vue'

const props = defineProps<{ gameId: string }>()

const { closeGame } = useGameModal()
const { games, state, error, ensureLoaded, refresh } = useLibrary()

const game = computed(() => games.value.find(({ id }) => id === props.gameId))

void ensureLoaded()
</script>

<template>
  <BaseDialog labelledby="game-title" width="880px" @close="closeGame">
    <GameDetails v-if="game" :key="game.id" :game="game" title-id="game-title" />
    <div v-else-if="state === 'loading'" class="loading">
      <h2 id="game-title" class="sr-only">Carregando jogo</h2>
      <div class="skeleton" />
    </div>
    <div v-else id="game-title" class="message">
      <StateMessage
        v-if="state === 'error'"
        title="O jogo não carregou"
        :message="error"
        :retry="refresh"
      />
      <StateMessage
        v-else
        title="Jogo não encontrado"
        message="Ele pode ter sido removido da biblioteca."
      >
        <button type="button" class="btn" @click="closeGame">Voltar</button>
      </StateMessage>
    </div>
  </BaseDialog>
</template>

<style scoped>
.loading .skeleton {
  height: min(70vh, 640px);
}

.message {
  padding-inline: clamp(16px, 4vw, 40px);
}
</style>
