<script setup lang="ts">
import { formatJson } from '@/lib/format'

defineProps<{ caption: string; text: string }>()
</script>

<template>
  <p>{{ caption }}</p>
  <pre tabindex="0" role="group" :aria-label="caption">{{ formatJson(text) }}</pre>
</template>

<style scoped>
p {
  margin-block: 4px;
}

pre {
  max-height: 260px;
  padding: 12px;
  overflow: auto;
  border-radius: var(--radius);
  background: var(--surface);
  color: var(--text);
  font-size: 0.8125rem;
  line-height: 1.5;
  overflow-wrap: anywhere;
  white-space: pre-wrap;
}
</style>
