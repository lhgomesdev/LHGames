<script setup lang="ts">
import type { GameStatus } from '@/api/types'
import { STATUSES } from '@/lib/status'

const status = defineModel<GameStatus>({ required: true })
</script>

<template>
  <div class="picker" role="group" aria-label="Status">
    <button
      v-for="{ value, label, icon } in STATUSES"
      :key="value"
      type="button"
      class="chip"
      :aria-pressed="status === value"
      @click="status = value"
    >
      <component :is="icon" aria-hidden="true" /> {{ label }}
    </button>
  </div>
</template>

<style scoped>
.picker {
  display: flex;
  flex-wrap: wrap;
  gap: 8px;
}
</style>
