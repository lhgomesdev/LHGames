<script setup lang="ts">
import { Bug } from '@lucide/vue'
import { useDevMode } from '@/composables/useDevMode'

const { devMode } = useDevMode()
</script>

<template>
  <button
    type="button"
    class="btn btn--quiet"
    :aria-pressed="devMode"
    title="Mostra como a IA chegou a cada resposta"
    @click="devMode = !devMode"
  >
    <Bug aria-hidden="true" /> Modo dev
  </button>
</template>

<style scoped>
.btn[aria-pressed='true'] {
  color: var(--accent);
}
</style>
