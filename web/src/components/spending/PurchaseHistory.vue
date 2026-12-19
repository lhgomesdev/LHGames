<script setup lang="ts">
import { Search } from '@lucide/vue'
import { computed, ref, watch } from 'vue'
import type { Purchase, PurchaseKind } from '@/api/types'
import { normalize } from '@/lib/format'
import { formatMoney } from '@/lib/money'
import { byDate, KINDS, sumCents, yearsOf } from '@/lib/spending'
import PurchaseItem from './PurchaseItem.vue'

const PAGE_SIZE = 50
const UNDATED = 'undated'

const props = defineProps<{ purchases: Purchase[] }>()
/** Vazio mostra tudo; `undated`, só as sem data; senão, um ano. */
const period = defineModel<string>('period', { required: true })

const search = ref('')
const kind = ref<PurchaseKind | ''>('')
const visibleCount = ref(PAGE_SIZE)

const found = computed(() => {
  const term = normalize(search.value)
  return props.purchases
    .filter((item) => !kind.value || item.kind === kind.value)
    .filter(isInPeriod)
    .filter(({ title, store, platform, note }) =>
      [title, store, platform, note].some((text) => normalize(text ?? '').includes(term)),
    )
    .sort(byDate)
})
const summary = computed(() => {
  const count = found.value.length
  return `${count} ${count === 1 ? 'gasto' : 'gastos'}, ${formatMoney(sumCents(found.value))}`
})

function isInPeriod({ purchased_on }: Purchase): boolean {
  if (period.value === UNDATED) return purchased_on === null
  return !period.value || Boolean(purchased_on?.startsWith(period.value))
}

function clearFilters() {
  search.value = ''
  kind.value = ''
  period.value = ''
}

watch([search, kind, period], () => (visibleCount.value = PAGE_SIZE))
</script>

<template>
  <section aria-labelledby="history-title">
    <h2 id="history-title" tabindex="-1">Histórico</h2>
    <div class="toolbar">
      <div class="search">
        <Search aria-hidden="true" />
        <input
          v-model="search"
          type="search"
          class="field"
          placeholder="Buscar por jogo, loja ou plataforma"
          aria-label="Buscar nos gastos"
        />
      </div>
      <select v-model="kind" class="field" aria-label="Filtrar por tipo">
        <option value="">Todos os tipos</option>
        <option v-for="{ value, label } in KINDS" :key="value" :value="value">{{ label }}</option>
      </select>
      <select v-model="period" class="field" aria-label="Filtrar por período">
        <option value="">Qualquer data</option>
        <option v-for="year in yearsOf(purchases)" :key="year" :value="year">{{ year }}</option>
        <option :value="UNDATED">Sem data</option>
      </select>
    </div>
    <p class="summary muted" role="status">{{ summary }}</p>

    <ul v-if="found.length">
      <PurchaseItem v-for="item in found.slice(0, visibleCount)" :key="item.id" :purchase="item" />
    </ul>
    <div v-else class="nothing">
      <p>Nenhum gasto com esses filtros.</p>
      <button type="button" class="btn" @click="clearFilters">Limpar filtros</button>
    </div>
    <button
      v-if="found.length > visibleCount"
      type="button"
      class="btn more"
      @click="visibleCount += PAGE_SIZE"
    >
      Mostrar mais
    </button>
  </section>
</template>

<style scoped>
h2 {
  font-size: 1.25rem;
  font-weight: 750;
  scroll-margin-top: calc(var(--nav-height) + 16px);
}

h2:focus {
  outline: none;
}

.toolbar {
  display: flex;
  gap: 10px;
  margin-top: 16px;
}

.search {
  position: relative;
  flex: 1;
}

.search svg {
  position: absolute;
  top: 13px;
  left: 13px;
  width: 18px;
  color: var(--text-muted);
  pointer-events: none;
}

.search .field {
  padding-left: 40px;
}

select {
  width: auto;
}

.summary {
  margin-top: 14px;
}

.nothing {
  display: grid;
  justify-items: start;
  gap: 14px;
  padding-block: 24px;
}

.more {
  width: 100%;
  margin-top: 16px;
}

@media (max-width: 767px) {
  .toolbar {
    flex-wrap: wrap;
  }

  .search {
    flex-basis: 100%;
  }

  select {
    flex: 1;
    min-width: 0;
  }
}
</style>
