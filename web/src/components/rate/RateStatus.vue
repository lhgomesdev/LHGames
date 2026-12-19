<script setup lang="ts">
import type { GameStatus } from '@/api/types'
import { STATUSES } from '@/lib/status'

const status = defineModel<GameStatus>({ required: true })

// Quem está aqui já foi jogado: a lista de desejos não se aplica.
const OPTIONS = STATUSES.filter(({ value }) => value !== 'wishlist')
</script>

<template>
  <div class="status" role="group" aria-label="Status">
    <button
      v-for="{ value, label, icon } in OPTIONS"
      :key="value"
      type="button"
      :aria-pressed="status === value"
      @click="status = value"
    >
      <component :is="icon" aria-hidden="true" /> {{ label }}
    </button>
  </div>
</template>

<style scoped>
.status {
  display: grid;
  grid-template-columns: repeat(5, 1fr);
  border: 1px solid var(--line);
  border-radius: 10px;
}

button {
  display: grid;
  align-content: center;
  place-items: center;
  gap: 3px;
  min-height: 46px;
  border-radius: 9px;
  color: var(--text-muted);
  font-size: 0.75rem;
  font-weight: 600;
  line-height: 1.1;
  transition:
    background-color 0.15s,
    color 0.15s;
}

button svg {
  width: 17px;
  height: 17px;
}

button:hover {
  color: var(--text);
}

button[aria-pressed='true'] {
  background: var(--surface-raised);
  color: var(--text);
}

button[aria-pressed='true'] svg {
  color: var(--accent);
}
</style>
