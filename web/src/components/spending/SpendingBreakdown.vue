<script setup lang="ts">
import { computed } from 'vue'
import { formatMoney } from '@/lib/money'
import type { SpendingGroup } from '@/lib/spending'

const MAX_ROWS = 6

const props = defineProps<{ title: string; groups: SpendingGroup[] }>()

const sum = (groups: SpendingGroup[]) => groups.reduce((total, { cents }) => total + cents, 0)

const total = computed(() => sum(props.groups))
const rows = computed(() => {
  const { groups } = props
  if (groups.length <= MAX_ROWS) return groups
  const rest = groups.slice(MAX_ROWS - 1)
  return [...groups.slice(0, MAX_ROWS - 1), { label: `Mais ${rest.length}`, cents: sum(rest) }]
})
const widest = computed(() => Math.max(...rows.value.map(({ cents }) => cents)))

function share(cents: number): string {
  const percent = Math.round((cents / total.value) * 100)
  return percent ? `${percent}%` : 'menos de 1%'
}
</script>

<template>
  <section>
    <h2>{{ title }}</h2>
    <ul>
      <li v-for="{ label, cents } in rows" :key="label">
        <span class="name">{{ label }}</span>
        <span class="value">
          {{ formatMoney(cents) }} <span class="muted">{{ share(cents) }}</span>
        </span>
        <span class="bar" :style="{ width: `${(cents / widest) * 100}%` }" aria-hidden="true" />
      </li>
    </ul>
  </section>
</template>

<style scoped>
h2 {
  font-size: 1.25rem;
  font-weight: 750;
}

ul {
  display: grid;
  gap: 14px;
  margin-top: 16px;
}

li {
  display: grid;
  grid-template-columns: 1fr auto;
  gap: 6px 12px;
}

.name {
  min-width: 0;
  overflow-wrap: anywhere;
}

.value {
  font-variant-numeric: tabular-nums;
}

.bar {
  grid-column: 1 / -1;
  min-width: 3px;
  height: 6px;
  border-radius: 0 3px 3px 0;
  background: var(--accent);
}
</style>
