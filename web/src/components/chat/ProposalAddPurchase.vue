<script setup lang="ts">
import { computed } from 'vue'
import type { PurchaseData } from '@/api/types'
import GameArt from '@/components/game/GameArt.vue'
import { useLibrary } from '@/composables/useLibrary'
import ProposalPurchases from './ProposalPurchases.vue'

const props = defineProps<{ payload: PurchaseData }>()

const { games } = useLibrary()
const game = computed(() => games.value.find(({ id }) => id === props.payload.game_id))
</script>

<template>
  <div class="game">
    <div class="cover">
      <GameArt :title="payload.title" :cover-url="game?.cover_url ?? null" variant="poster" />
    </div>
    <div class="info">
      <p class="title">{{ payload.title }}</p>
      <ProposalPurchases :purchases="[payload]" />
    </div>
  </div>
</template>

<style scoped>
.game {
  display: flex;
  gap: 16px;
}

.cover {
  flex: none;
  align-self: start;
  width: 72px;
  overflow: hidden;
  aspect-ratio: 3 / 4;
}

.info {
  flex: 1;
  min-width: 0;
}

.title {
  font-size: 1.125rem;
  font-weight: 700;
  line-height: 1.25;
}
</style>
