<script setup lang="ts">
import { computed, ref } from 'vue'
import type { Purchase } from '@/api/types'
import { formatMonth, formatShortMonth, today } from '@/lib/format'
import { formatCompactMoney, formatMoney } from '@/lib/money'
import { boughtIn, lastMonths, monthsOfYear, sumCents, yearsOf } from '@/lib/spending'

const props = defineProps<{ purchases: Purchase[]; limit: number | null }>()

const year = ref('') // vazio mostra os últimos 12 meses
const activeMonth = ref<string | null>(null)

const months = computed(() => {
  const keys = year.value ? monthsOfYear(year.value) : lastMonths(today(), 12)
  return keys.map((key) => ({ key, cents: sumCents(boughtIn(props.purchases, key)) }))
})
const top = computed(() =>
  roundUp(Math.max(props.limit ?? 0, ...months.value.map(({ cents }) => cents))),
)
const readout = computed(() => {
  const active = months.value.find(({ key }) => key === activeMonth.value)
  if (active) return { cents: active.cents, label: `em ${formatMonth(active.key)}` }
  return {
    cents: months.value.reduce((total, { cents }) => total + cents, 0),
    label: year.value ? `em ${year.value}` : 'nos últimos 12 meses',
  }
})

const percent = (cents: number) => `${(cents / top.value) * 100}%`

/** Próximo número redondo (1, 2 ou 5 seguido de zeros), com mínimo de R$ 10. */
function roundUp(cents: number): number {
  const value = Math.max(cents, 1000)
  const magnitude = 10 ** Math.floor(Math.log10(value))
  return [1, 2, 5, 10].map((step) => step * magnitude).find((step) => step >= value) ?? value
}
</script>

<template>
  <section aria-labelledby="monthly-title">
    <header>
      <h2 id="monthly-title">Mês a mês</h2>
      <select v-model="year" class="field" aria-label="Período do gráfico">
        <option value="">Últimos 12 meses</option>
        <option v-for="option in yearsOf(purchases)" :key="option" :value="option">
          {{ option }}
        </option>
      </select>
    </header>
    <p class="readout muted">
      <strong>{{ formatMoney(readout.cents) }}</strong> {{ readout.label }}
    </p>

    <div class="chart" aria-hidden="true" @pointerleave="activeMonth = null">
      <div class="plot">
        <div class="tick" style="bottom: 100%">
          <span>{{ formatCompactMoney(top) }}</span>
        </div>
        <div class="tick" style="bottom: 50%">
          <span>{{ formatCompactMoney(top / 2) }}</span>
        </div>
        <div class="tick" style="bottom: 0"><span>0</span></div>
        <div class="columns">
          <div
            v-for="{ key, cents } in months"
            :key="key"
            class="column"
            :class="{ active: key === activeMonth }"
            @pointerenter="activeMonth = key"
            @pointerdown="activeMonth = key"
          >
            <div v-if="cents" class="bar" :style="{ height: percent(cents) }" />
          </div>
        </div>
        <div v-if="limit" class="limit" :style="{ bottom: percent(limit) }" />
      </div>
      <div class="months">
        <span v-for="{ key } in months" :key="key" :class="{ active: key === activeMonth }">
          {{ formatShortMonth(key) }}
        </span>
      </div>
      <p v-if="limit" class="legend muted">
        <span class="dash" /> Limite de {{ formatMoney(limit) }} por mês
      </p>
    </div>

    <details>
      <summary>Ver os valores em tabela</summary>
      <table>
        <thead>
          <tr>
            <th scope="col">Mês</th>
            <th scope="col">Gasto</th>
          </tr>
        </thead>
        <tbody>
          <tr v-for="{ key, cents } in months" :key="key">
            <th scope="row">{{ formatMonth(key) }}</th>
            <td>{{ formatMoney(cents) }}</td>
          </tr>
        </tbody>
      </table>
    </details>
  </section>
</template>

<style scoped>
header {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  justify-content: space-between;
  gap: 8px 16px;
}

h2 {
  font-size: 1.25rem;
  font-weight: 750;
}

select {
  width: auto;
}

.readout {
  margin-top: 4px;
}

strong {
  color: var(--text);
  font-size: 1.125rem;
  font-weight: 750;
}

.chart {
  --axis: 64px;

  margin-top: 24px;
}

.plot {
  position: relative;
  height: 200px;
  margin-left: var(--axis);
}

.tick {
  position: absolute;
  right: 0;
  left: 0;
  height: 1px;
  background: var(--line);
}

.tick span {
  position: absolute;
  right: calc(100% + 10px);
  color: var(--text-muted);
  font-size: 0.8125rem;
  white-space: nowrap;
  translate: 0 -50%;
}

.columns {
  position: absolute;
  inset: 0;
  display: flex;
}

.column {
  display: flex;
  flex: 1;
  align-items: flex-end;
  justify-content: center;
  border-radius: 4px 4px 0 0;
}

.column.active {
  background: rgb(255 255 255 / 0.06);
}

.bar {
  width: min(24px, 100% - 4px);
  min-height: 3px;
  border-radius: 4px 4px 0 0;
  background: var(--accent);
}

.limit {
  position: absolute;
  right: 0;
  left: 0;
  border-top: 1.5px dashed var(--text-muted);
  pointer-events: none;
}

.months {
  display: flex;
  margin: 8px 0 0 var(--axis);
  color: var(--text-muted);
  font-size: 0.8125rem;
  text-align: center;
}

.months span {
  flex: 1;
  min-width: 0;
}

.months .active {
  color: var(--text);
}

.legend {
  display: flex;
  align-items: center;
  gap: 8px;
  margin: 10px 0 0 var(--axis);
  font-size: 0.875rem;
}

.dash {
  width: 20px;
  border-top: 1.5px dashed var(--text-muted);
}

details {
  margin-top: 8px;
}

summary {
  width: fit-content;
  padding-block: 10px;
  color: var(--text-muted);
  cursor: pointer;
}

summary:hover {
  color: var(--text);
}

table {
  width: min(100%, 360px);
  border-collapse: collapse;
}

th,
td {
  padding-block: 6px;
  border-bottom: 1px solid var(--line);
  font-weight: 500;
  text-align: left;
}

thead th {
  color: var(--text-muted);
}

tr > :last-child {
  font-variant-numeric: tabular-nums;
  text-align: right;
}

@media (max-width: 767px) {
  .chart {
    --axis: 56px;
  }

  .months {
    font-size: 0.75rem;
  }
}
</style>
