<script setup lang="ts">
import { Undo2 } from '@lucide/vue'
import { computed, nextTick, ref, useTemplateRef, watch } from 'vue'
import GameArt from '@/components/game/GameArt.vue'
import MoneyField from '@/components/spending/MoneyField.vue'
import StoreField from '@/components/spending/StoreField.vue'
import StateMessage from '@/components/ui/StateMessage.vue'
import { useFillPrices } from '@/composables/useFillPrices'
import { useLibrary } from '@/composables/useLibrary'
import { useSpending } from '@/composables/useSpending'
import { formatHours } from '@/lib/format'
import { formatMoney, MONEY_ERROR, parseMoney } from '@/lib/money'

const library = useLibrary()
const spending = useSpending()
const { current, amount, store, history, prices, total, start, setPrice, skip, undo } =
  useFillPrices()

const error = ref('')
const amountField = useTemplateRef('amountField')
const summaryTitle = useTemplateRef('summaryTitle')

const states = computed(() => [library.state.value, spending.state.value])
const loadError = computed(() =>
  library.state.value === 'error' ? library.error.value : spending.error.value,
)
const filledCents = computed(() => prices.value.reduce((sum, { cents }) => sum + cents, 0))
const lastAction = computed(() => {
  const last = history.value.at(-1)
  if (!last) return ''
  if (last.kind === 'skip') return `${last.game.title}: pulado`
  return `${last.game.title}: ${last.cents ? formatMoney(last.cents) : 'de graça'}`
})

function saveTyped() {
  const cents = parseMoney(amount.value)
  if (cents !== null) return setPrice(cents)
  error.value = amount.value.trim() ? MONEY_ERROR : 'Digite o valor, ou use "De graça" ou "Pular".'
}

async function undoLast() {
  undo()
  await nextTick()
  amountField.value?.focus()
}

function load() {
  void library.ensureLoaded()
  void spending.ensureLoaded()
}

watch([amount, current], () => (error.value = ''))
watch(amountField, (field) => field?.focus())
watch(summaryTitle, (title) => title?.focus())
watch(
  states,
  (values) => {
    if (values.every((value) => value === 'ready')) start()
  },
  { immediate: true },
)
load()
</script>

<template>
  <div class="page">
    <h1 class="page-title">Preencher valores</h1>

    <StateMessage
      v-if="states.includes('error')"
      title="Os jogos não carregaram"
      :message="loadError"
      :retry="load"
    />

    <div v-else-if="states.includes('loading')" class="skeleton" role="status">
      <span class="sr-only">Carregando os jogos</span>
    </div>

    <template v-else-if="current">
      <p class="muted">
        {{ history.length + 1 }} de {{ total }}, dos mais jogados para os menos. Pare quando quiser:
        cada valor já fica salvo.
      </p>

      <form @submit.prevent="saveTyped">
        <div class="game">
          <div class="cover">
            <GameArt :title="current.title" :cover-url="current.cover_url" variant="poster" />
          </div>
          <div class="heading" aria-live="polite">
            <h2>{{ current.title }}</h2>
            <p class="muted">
              {{ current.platform }} · {{ formatHours(current.hours_played) }} jogadas
            </p>
          </div>
        </div>

        <label for="fill-amount" class="label">Quanto você pagou?</label>
        <MoneyField
          ref="amountField"
          v-model="amount"
          class="amount"
          input-id="fill-amount"
          :error="error"
        />
        <!-- Sem isto o campo perderia o foco, e o teclado do celular fecharia a cada toque. -->
        <div class="actions" @mousedown.prevent>
          <button type="submit" class="btn btn--primary">Salvar e ir ao próximo</button>
          <button type="button" class="btn" @click="setPrice(0)">De graça</button>
          <button type="button" class="btn" @click="skip">Pular</button>
        </div>
      </form>

      <div v-if="history.length" class="last">
        <p class="muted">{{ lastAction }}</p>
        <button type="button" class="btn btn--quiet" @click="undoLast">
          <Undo2 aria-hidden="true" /> Desfazer
        </button>
      </div>

      <div class="store">
        <label for="fill-store" class="label">
          Loja dos próximos <span class="muted">(opcional)</span>
        </label>
        <StoreField v-model="store" input-id="fill-store" />
      </div>
    </template>

    <section v-else-if="history.length" class="summary">
      <h2 ref="summaryTitle" tabindex="-1">
        {{ prices.length === 1 ? '1 jogo preenchido' : `${prices.length} jogos preenchidos` }}
      </h2>
      <p class="muted">
        {{ formatMoney(filledCents) }} nesta rodada. Os pulados continuam aqui para quando você
        lembrar.
      </p>
      <div class="actions">
        <RouterLink to="/gastos" class="btn btn--primary">Ver meus gastos</RouterLink>
        <button type="button" class="btn" @click="undoLast">
          <Undo2 aria-hidden="true" /> Desfazer o último
        </button>
      </div>
    </section>

    <StateMessage
      v-else
      title="Nenhum jogo sem valor"
      message="Aqui aparecem os jogos da biblioteca que ainda não têm o preço informado."
    >
      <RouterLink to="/gastos" class="btn">Ver meus gastos</RouterLink>
    </StateMessage>
  </div>
</template>

<style scoped>
.page {
  max-width: calc(520px + var(--gutter) * 2);
  margin-inline: auto;
}

.page-title {
  margin-bottom: 8px;
}

.skeleton {
  height: 320px;
  margin-top: 24px;
}

form {
  margin-top: 24px;
}

.game {
  display: flex;
  align-items: center;
  gap: 16px;
  margin-bottom: 20px;
}

.cover {
  flex: none;
  width: 84px;
  overflow: hidden;
  aspect-ratio: 3 / 4;
  border-radius: var(--radius);
}

.heading {
  min-width: 0;
}

h2 {
  font-size: 1.375rem;
  font-weight: 750;
  overflow-wrap: anywhere;
}

h2:focus {
  outline: none;
}

/* Título longo não pode empurrar os botões, que são tocados em sequência. */
.heading h2 {
  display: -webkit-box;
  overflow: hidden;
  -webkit-box-orient: vertical;
  -webkit-line-clamp: 3;
}

.amount {
  font-size: 1.25rem;
}

.actions {
  display: flex;
  flex-wrap: wrap;
  gap: 8px;
  margin-top: 12px;
}

.actions .btn {
  flex: 1 0 auto;
}

.last {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 12px;
  margin-top: 12px;
}

.last p {
  min-width: 0;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.last .btn {
  flex: none;
}

.store {
  margin-top: 28px;
}

.summary {
  padding-block: 24px;
}

.summary p {
  margin-top: 8px;
}

@media (max-width: 767px) {
  .actions .btn--primary {
    flex-basis: 100%;
  }
}
</style>
