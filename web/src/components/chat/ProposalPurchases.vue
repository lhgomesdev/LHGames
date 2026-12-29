<script setup lang="ts">
import type { PurchaseDetails } from '@/api/types'
import { formatDay } from '@/lib/format'
import { formatMoney } from '@/lib/money'
import { kindLabel } from '@/lib/spending'

defineProps<{ purchases: PurchaseDetails[] }>()

const details = ({ kind, note, store, purchased_on }: PurchaseDetails) =>
  [kind !== 'game' && kindLabel(kind), note, store, purchased_on && formatDay(purchased_on)]
    .filter(Boolean)
    .join(' · ')
</script>

<template>
  <ul aria-label="Gastos">
    <li v-for="(purchase, index) in purchases" :key="index">
      <strong>{{ purchase.amount_cents ? formatMoney(purchase.amount_cents) : 'De graça' }}</strong>
      <span class="muted">{{ details(purchase) }}</span>
    </li>
  </ul>
</template>

<style scoped>
ul {
  display: grid;
  gap: 4px;
  margin-top: 10px;
}

li {
  display: flex;
  flex-wrap: wrap;
  align-items: baseline;
  gap: 2px 12px;
  overflow-wrap: anywhere;
}

.muted {
  font-size: 0.9375rem;
}
</style>
