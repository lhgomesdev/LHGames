<script setup lang="ts">
import { ChevronRight, TriangleAlert } from '@lucide/vue'

/** `warning` descreve o que pede atenção; sem ele, o resumo aparece sem alerta. */
defineProps<{ summary: string; model: string | null; warning?: string }>()
</script>

<template>
  <details>
    <summary>
      <ChevronRight class="chevron" aria-hidden="true" />
      <span>{{ summary }}</span>
      <TriangleAlert v-if="warning" class="warn" role="img" :aria-label="warning" />
    </summary>
    <p v-if="model" class="model">{{ model }}</p>
    <slot />
  </details>
</template>

<style scoped>
details {
  min-width: 0;
  color: var(--text-muted);
  font-size: 0.875rem;
}

summary {
  display: flex;
  align-items: center;
  gap: 8px;
  min-height: 36px;
  cursor: pointer;
  list-style: none;
}

summary::-webkit-details-marker {
  display: none;
}

summary:hover {
  color: var(--text);
}

svg {
  flex: none;
  width: 16px;
  height: 16px;
}

details[open] > summary .chevron {
  rotate: 90deg;
}

.warn {
  color: var(--warning);
}

.model {
  margin-bottom: 12px;
  overflow-wrap: anywhere;
}

@media (max-width: 767px) {
  summary {
    min-height: 44px;
  }
}
</style>
