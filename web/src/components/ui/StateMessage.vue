<script setup lang="ts">
import { RotateCw } from '@lucide/vue'

defineProps<{ title: string; message: string; retry?: () => unknown }>()
</script>

<template>
  <div class="state">
    <h2>{{ title }}</h2>
    <p class="muted">{{ message }}</p>
    <div class="actions">
      <button v-if="retry" type="button" class="btn" @click="retry">
        <RotateCw aria-hidden="true" /> Tentar de novo
      </button>
      <slot />
    </div>
  </div>
</template>

<style scoped>
.state {
  max-width: 52ch;
  padding-block: clamp(32px, 8vh, 88px);
}

h2 {
  margin-bottom: 12px;
  font-size: 1.25rem;
  font-weight: 750;
}

.actions {
  display: flex;
  flex-wrap: wrap;
  gap: 12px;
  margin-top: 24px;
}
</style>
