<script setup lang="ts">
import { useGameModal } from '@/composables/useGameModal'

defineProps<{
  title: string
  items: { key: string; title: string; gameId: string | null; value: string; detail?: string }[]
}>()

const { openGame } = useGameModal()
</script>

<template>
  <section>
    <h2>{{ title }}</h2>
    <ol>
      <li v-for="item in items" :key="item.key">
        <button v-if="item.gameId" type="button" class="name" @click="openGame(item.gameId)">
          {{ item.title }}
        </button>
        <span v-else class="name">{{ item.title }}</span>
        <span class="value">{{ item.value }}</span>
        <span v-if="item.detail" class="detail muted">{{ item.detail }}</span>
      </li>
    </ol>
  </section>
</template>

<style scoped>
h2 {
  font-size: 1.25rem;
  font-weight: 750;
}

ol {
  margin-top: 8px;
}

li {
  display: grid;
  grid-template-columns: 1fr auto;
  align-items: center;
  gap: 0 12px;
  min-height: 44px;
  padding-block: 8px;
  border-bottom: 1px solid var(--line);
}

.name {
  display: -webkit-box;
  min-width: 0;
  overflow: hidden;
  overflow-wrap: anywhere;
  text-align: left;
  -webkit-box-orient: vertical;
  -webkit-line-clamp: 2;
}

button.name:hover {
  text-decoration: underline;
  text-underline-offset: 3px;
}

.value {
  font-weight: 650;
  font-variant-numeric: tabular-nums;
}

.detail {
  grid-column: 1 / -1;
  font-size: 0.875rem;
}
</style>
