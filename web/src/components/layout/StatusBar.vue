<script setup lang="ts">
import { computed } from 'vue'
import { useLibrary } from '@/composables/useLibrary'
import { useServer } from '@/composables/useServer'
import { useSteamImport } from '@/composables/useSteamImport'
import { libraryStats } from '@/lib/libraryStats'

const { games, state, ensureLoaded } = useLibrary()
const { health } = useServer()
const { isAvailable: hasSteam } = useSteamImport()

const stats = computed(() => (state.value === 'ready' ? libraryStats(games.value) : ['? jogos']))
const services = computed(() => [
  `ia: ${health.value ? (health.value.ai ? 'on' : 'off') : '?'}`,
  `steam: ${health.value ? (hasSteam.value ? 'on' : 'off') : '?'}`,
])

const year = new Date().getFullYear()

void ensureLoaded()
</script>

<template>
  <footer class="status" aria-label="Resumo da biblioteca">
    <span v-for="stat in stats" :key="stat">{{ stat }}</span>
    <span v-for="(service, index) in services" :key="service" :class="{ first: index === 0 }">
      {{ service }}
    </span>
    <span>© {{ year }}</span>
  </footer>
</template>

<style scoped>
.status {
  position: fixed;
  z-index: 20;
  right: 0;
  bottom: 0;
  left: 0;
  display: flex;
  align-items: center;
  gap: 24px;
  height: var(--bottom-nav-height);
  padding-inline: var(--gutter);
  overflow: hidden;
  border-top: 1px solid var(--line);
  background: var(--bg);
  color: var(--text-muted);
  font-size: 0.8125rem;
  white-space: nowrap;
}

.first {
  margin-left: auto;
}

@media (max-width: 767px) {
  .status {
    display: none;
  }
}
</style>
