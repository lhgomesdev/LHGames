<script setup lang="ts">
import { ListChecks, Plus } from '@lucide/vue'
import { computed, nextTick, ref, useTemplateRef } from 'vue'
import GameRanking from '@/components/spending/GameRanking.vue'
import MonthlyChart from '@/components/spending/MonthlyChart.vue'
import MonthlyLimit from '@/components/spending/MonthlyLimit.vue'
import PurchaseForm from '@/components/spending/PurchaseForm.vue'
import PurchaseHistory from '@/components/spending/PurchaseHistory.vue'
import SpendingBreakdown from '@/components/spending/SpendingBreakdown.vue'
import StateMessage from '@/components/ui/StateMessage.vue'
import { useLibrary } from '@/composables/useLibrary'
import { useSpending } from '@/composables/useSpending'
import { formatHours, formatMonth, today } from '@/lib/format'
import { formatCostPerHour, formatMoney } from '@/lib/money'
import {
  boughtIn,
  costByGame,
  groupSpending,
  kindLabel,
  MIN_HOURS_FOR_VALUE,
  sumCents,
  valueByGame,
  type GameValue,
} from '@/lib/spending'

const RANKING_SIZE = 5

const { games, ensureLoaded: ensureLibraryLoaded } = useLibrary()
const { purchases, monthlyLimit, unpricedGames, state, error, load, ensureLoaded } = useSpending()

const adding = ref(false)
const historyPeriod = ref('')
const addButton = useTemplateRef('addButton')

const thisMonth = today().slice(0, 7)
const thisYear = today().slice(0, 4)

const total = computed(() => sumCents(purchases.value))
const monthTotal = computed(() => sumCents(boughtIn(purchases.value, thisMonth)))
const yearTotal = computed(() => sumCents(boughtIn(purchases.value, thisYear)))
const undated = computed(() => purchases.value.filter((item) => item.purchased_on === null))

const breakdowns = computed(() => [
  {
    title: 'Por plataforma',
    groups: groupSpending(purchases.value, ({ platform }) => platform ?? 'Não informada'),
  },
  {
    title: 'Por loja',
    groups: groupSpending(purchases.value, ({ store }) => store ?? 'Não informada'),
  },
  { title: 'Por tipo', groups: groupSpending(purchases.value, ({ kind }) => kindLabel(kind)) },
])

const rankings = computed(() => {
  const values = valueByGame(purchases.value, games.value)
  // Com poucos jogos, cada um aparece em só uma das listas.
  const half = Math.ceil(values.length / 2)
  const best = values.slice(0, half)
  const worst = values.slice(half).reverse()
  const priciest = costByGame(purchases.value)
  return [
    { title: 'Mais bem aproveitados', items: best.slice(0, RANKING_SIZE).map(toRankedValue) },
    { title: 'Hora mais cara', items: worst.slice(0, RANKING_SIZE).map(toRankedValue) },
    {
      title: 'Mais caros',
      items: priciest
        .slice(0, RANKING_SIZE)
        .map((cost) => ({ ...cost, value: formatMoney(cost.cents) })),
    },
  ].filter(({ items }) => items.length > 0)
})

function toRankedValue(game: GameValue) {
  return {
    ...game,
    value: formatCostPerHour(game.centsPerHour),
    detail: `${formatMoney(game.cents)} em ${formatHours(game.hours)}`,
  }
}

async function closeForm() {
  adding.value = false
  await nextTick()
  addButton.value?.focus()
}

async function showUndated() {
  historyPeriod.value = 'undated'
  await nextTick()
  const heading = document.getElementById('history-title')
  heading?.scrollIntoView({ behavior: 'smooth' })
  heading?.focus({ preventScroll: true })
}

void ensureLoaded()
void ensureLibraryLoaded()
</script>

<template>
  <div class="page">
    <h1 class="page-title">Gastos</h1>

    <div v-if="state === 'loading'" class="loading" aria-busy="true">
      <p class="sr-only" role="status">Carregando os gastos</p>
      <div class="skeleton" />
      <div class="skeleton chart" />
      <div class="skeleton" />
    </div>

    <StateMessage
      v-else-if="state === 'error'"
      title="Os gastos não carregaram"
      :message="error"
      :retry="load"
    />

    <template v-else>
      <StateMessage
        v-if="!purchases.length && !adding"
        title="Quanto você já gastou com jogos?"
        message="Informe o que pagou e veja o total, o gasto de cada mês e quanto custou cada hora jogada."
      >
        <RouterLink v-if="unpricedGames.length" to="/gastos/preencher" class="btn btn--primary">
          <ListChecks aria-hidden="true" /> Preencher meus jogos
        </RouterLink>
        <button ref="addButton" type="button" class="btn" @click="adding = true">
          <Plus aria-hidden="true" /> Registrar um gasto
        </button>
      </StateMessage>

      <template v-if="purchases.length">
        <div class="overview">
          <div>
            <p class="total">{{ formatMoney(total) }}</p>
            <p class="muted">no total, {{ formatMoney(yearTotal) }} em {{ thisYear }}</p>
            <p v-if="undated.length" class="undated muted">
              {{ formatMoney(sumCents(undated)) }} sem data: entram no total, mas não em meses e
              anos. <button type="button" @click="showUndated">Ver quais</button>
            </p>
          </div>
          <div>
            <p class="month">
              <strong>{{ formatMoney(monthTotal) }}</strong>
              <span class="muted"> em {{ formatMonth(thisMonth) }}</span>
            </p>
            <MonthlyLimit :spent="monthTotal" />
          </div>
        </div>

        <div v-if="!adding" class="actions">
          <button ref="addButton" type="button" class="btn btn--primary" @click="adding = true">
            <Plus aria-hidden="true" /> Registrar um gasto
          </button>
          <RouterLink v-if="unpricedGames.length" to="/gastos/preencher" class="btn">
            <ListChecks aria-hidden="true" /> Preencher jogos sem valor ({{ unpricedGames.length }})
          </RouterLink>
        </div>
      </template>

      <PurchaseForm v-if="adding" class="new" @close="closeForm" />

      <template v-if="purchases.length">
        <MonthlyChart :purchases="purchases" :limit="monthlyLimit" />
        <template v-if="total > 0">
          <div class="columns">
            <SpendingBreakdown v-for="item in breakdowns" :key="item.title" v-bind="item" />
          </div>
          <div class="columns">
            <GameRanking v-for="item in rankings" :key="item.title" v-bind="item" />
          </div>
          <p class="rule muted">
            O custo por hora considera jogos pagos com pelo menos {{ MIN_HOURS_FOR_VALUE }} horas
            jogadas e soma DLCs e compras dentro do jogo.
          </p>
        </template>
        <PurchaseHistory v-model:period="historyPeriod" :purchases="purchases" />
      </template>
    </template>
  </div>
</template>

<style scoped>
.page {
  max-width: calc(1120px + var(--gutter) * 2);
  margin-inline: auto;
}

.loading {
  display: grid;
  gap: 24px;
  margin-top: 28px;
}

.loading .skeleton {
  height: 120px;
}

.loading .chart {
  height: 260px;
}

.overview {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 28px clamp(32px, 6vw, 80px);
  margin-top: 28px;
}

.overview > * {
  min-width: 0;
}

.total {
  font-size: clamp(2.25rem, 6vw, 3.5rem);
  font-weight: 800;
  letter-spacing: -0.02em;
  line-height: 1.1;
  overflow-wrap: anywhere;
}

.undated {
  margin-top: 10px;
  font-size: 0.9375rem;
}

.undated button {
  margin-block: -10px;
  padding-block: 10px;
  color: var(--text);
  text-decoration: underline;
  text-underline-offset: 3px;
}

.month {
  margin-bottom: 12px;
}

.month strong {
  font-size: 1.5rem;
  font-weight: 750;
}

.actions {
  display: flex;
  flex-wrap: wrap;
  gap: 10px;
  margin-top: 28px;
}

.new {
  max-width: 720px;
  margin-top: 28px;
}

section {
  margin-top: 48px;
}

.columns {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(280px, 1fr));
  gap: 0 48px;
}

.columns > * {
  min-width: 0;
}

.rule {
  margin-top: 14px;
  font-size: 0.875rem;
}

@media (max-width: 767px) {
  .overview {
    grid-template-columns: 1fr;
  }

  .actions .btn {
    flex: 1 0 auto;
  }
}
</style>
