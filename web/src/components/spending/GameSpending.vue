<script setup lang="ts">
import { Plus, RotateCw } from '@lucide/vue'
import { computed, nextTick, ref, useTemplateRef } from 'vue'
import { errorMessage } from '@/api/client'
import type { Game } from '@/api/types'
import { useSpending } from '@/composables/useSpending'
import { today } from '@/lib/format'
import { formatCostPerHour, formatMoney, MONEY_ERROR, parseMoney } from '@/lib/money'
import { byDate, pricedGameIds, sumCents } from '@/lib/spending'
import MoneyField from './MoneyField.vue'
import PurchaseForm from './PurchaseForm.vue'
import PurchaseItem from './PurchaseItem.vue'

const props = defineProps<{ game: Game }>()

const { purchases, state, error, load, ensureLoaded, addPurchase } = useSpending()

const amount = ref('')
const boughtToday = ref(false)
const quickError = ref('')
const saving = ref(false)
const adding = ref(false)
const amountField = useTemplateRef('amountField')
const addButton = useTemplateRef('addButton')

const own = computed(() =>
  purchases.value.filter(({ game_id }) => game_id === props.game.id).sort(byDate),
)
const total = computed(() => sumCents(own.value))
const isPriced = computed(() => pricedGameIds(own.value).has(props.game.id))
const costPerHour = computed(() =>
  isPriced.value && total.value > 0 && props.game.hours_played > 0
    ? formatCostPerHour(total.value / props.game.hours_played)
    : null,
)
// Um jogo desejado ainda não foi comprado, então não faz sentido perguntar o preço.
const isVisible = computed(() => props.game.status !== 'wishlist' || own.value.length > 0)

function saveTyped() {
  const cents = parseMoney(amount.value)
  if (cents !== null) return savePrice(cents)
  quickError.value = MONEY_ERROR
  amountField.value?.focus()
}

async function savePrice(cents: number) {
  if (saving.value) return
  saving.value = true
  quickError.value = ''
  try {
    await addPurchase({
      title: props.game.title,
      amount_cents: cents,
      kind: 'game',
      game_id: props.game.id,
      platform: props.game.platform,
      store: null,
      purchased_on: boughtToday.value ? today() : null,
      note: '',
    })
    amount.value = ''
    boughtToday.value = false
    await closeForm()
  } catch (cause) {
    quickError.value = errorMessage(cause)
  } finally {
    saving.value = false
  }
}

async function closeForm() {
  adding.value = false
  await nextTick()
  addButton.value?.focus()
}

void ensureLoaded()
</script>

<template>
  <section v-if="isVisible" aria-labelledby="spending-title" :aria-busy="state === 'loading'">
    <div class="top">
      <h3 id="spending-title">Gastos</h3>
      <p v-if="own.length" role="status">
        <span v-if="costPerHour" class="muted">{{ costPerHour }}</span>
        <strong>{{ total ? formatMoney(total) : 'De graça' }}</strong>
      </p>
    </div>

    <div v-if="state === 'loading'" class="skeleton" role="status">
      <span class="sr-only">Carregando gastos</span>
    </div>

    <div v-else-if="state === 'error'" class="failed" role="alert">
      <p>{{ error }}</p>
      <button type="button" class="btn" @click="load">
        <RotateCw aria-hidden="true" /> Tentar de novo
      </button>
    </div>

    <template v-else>
      <form v-if="!isPriced" @submit.prevent="saveTyped">
        <label for="price" class="label">Quanto você pagou?</label>
        <div class="quick">
          <MoneyField
            ref="amountField"
            v-model="amount"
            class="price"
            input-id="price"
            :error="quickError"
          />
          <button type="submit" class="btn btn--primary" :disabled="saving">Salvar</button>
          <button type="button" class="btn" :disabled="saving" @click="savePrice(0)">
            Foi de graça
          </button>
          <label class="today">
            <input v-model="boughtToday" type="checkbox" /> Comprei hoje
          </label>
        </div>
      </form>

      <ul v-if="own.length">
        <PurchaseItem
          v-for="purchase in own"
          :key="purchase.id"
          :purchase="purchase"
          :game="game"
        />
      </ul>

      <PurchaseForm v-if="adding" :game="game" class="extra" @close="closeForm" />
      <button
        v-else
        ref="addButton"
        type="button"
        class="btn btn--quiet add"
        @click="adding = true"
      >
        <Plus aria-hidden="true" /> Adicionar DLC ou outro gasto
      </button>
    </template>
  </section>
</template>

<style scoped>
.top {
  display: flex;
  flex-wrap: wrap;
  align-items: baseline;
  justify-content: space-between;
  gap: 4px 16px;
  margin-bottom: 10px;
}

h3 {
  font-size: 1.25rem;
  font-weight: 750;
}

strong {
  margin-left: 12px;
  font-size: 1.125rem;
  font-weight: 750;
}

.skeleton {
  height: 78px;
}

.failed {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  justify-content: space-between;
  gap: 12px 20px;
}

.quick {
  display: flex;
  flex-wrap: wrap;
  align-items: flex-start;
  gap: 8px;
}

.price {
  flex: 0 1 180px;
}

.today {
  display: flex;
  align-items: center;
  gap: 8px;
  min-height: 44px;
  padding-inline: 8px;
  cursor: pointer;
}

.today input {
  width: 18px;
  height: 18px;
  accent-color: var(--accent);
}

.extra {
  margin-top: 14px;
}

.add {
  margin: 4px 0 0 -18px;
}

@media (max-width: 767px) {
  .price {
    flex: 1 1 calc(100% - 100px);
  }
}
</style>
