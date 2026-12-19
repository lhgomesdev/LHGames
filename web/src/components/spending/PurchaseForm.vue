<script setup lang="ts">
import { computed, onMounted, reactive, ref, useId, useTemplateRef } from 'vue'
import { errorMessage } from '@/api/client'
import type { Game, Purchase, PurchaseData, PurchaseKind } from '@/api/types'
import PlatformField from '@/components/game/PlatformField.vue'
import { useLibrary } from '@/composables/useLibrary'
import { useSpending } from '@/composables/useSpending'
import { today } from '@/lib/format'
import { formatMoneyInput, MONEY_ERROR, parseMoney } from '@/lib/money'
import { GAME_KINDS, KINDS } from '@/lib/spending'
import MoneyField from './MoneyField.vue'
import StoreField from './StoreField.vue'

/** Com `purchase`, edita. Com `game`, o gasto é desse jogo e não há o que escolher. */
const props = defineProps<{ purchase?: Purchase; game?: Game }>()
const emit = defineEmits<{ close: [] }>()

const { games } = useLibrary()
const { addPurchase, replacePurchase } = useSpending()

const id = useId()
const maxDate = today()
const amountField = useTemplateRef('amountField')

const draft = reactive(initialDraft())
const amountError = ref('')
const saveError = ref('')
const saving = ref(false)

const kinds = computed(() =>
  props.game ? KINDS.filter(({ value }) => GAME_KINDS.includes(value)) : KINDS,
)
const sortedGames = computed(() =>
  [...games.value].sort((a, b) => a.title.localeCompare(b.title, 'pt-BR')),
)
const canPickGame = computed(() => !props.game && GAME_KINDS.includes(draft.kind))
const linkedGame = computed(
  () => props.game ?? (canPickGame.value ? findGame(draft.gameId) : undefined),
)

function findGame(gameId: string): Game | undefined {
  return games.value.find((game) => game.id === gameId)
}

function initialDraft() {
  const { purchase, game } = props
  const kind: PurchaseKind = purchase?.kind ?? (game ? 'dlc' : 'game')
  return {
    amount: purchase ? formatMoneyInput(purchase.amount_cents) : '',
    kind,
    gameId: purchase?.game_id ?? '',
    title: purchase?.title ?? '',
    platform: (purchase ? purchase.platform : game?.platform) ?? '',
    store: purchase?.store ?? '',
    // Na tela de gastos, quem registra uma compra em geral acabou de fazê-la.
    date: purchase ? (purchase.purchased_on ?? '') : game ? '' : maxDate,
    note: purchase?.note ?? '',
  }
}

function onGamePicked() {
  draft.platform = findGame(draft.gameId)?.platform ?? draft.platform
}

function toData(amountCents: number): PurchaseData {
  return {
    title: linkedGame.value?.title ?? draft.title.trim(),
    amount_cents: amountCents,
    kind: draft.kind,
    game_id: linkedGame.value?.id ?? null,
    platform: draft.platform.trim() || null,
    store: draft.store.trim() || null,
    purchased_on: draft.date || null,
    note: draft.note.trim(),
  }
}

async function save() {
  if (saving.value) return
  const cents = parseMoney(draft.amount)
  amountError.value = cents === null ? MONEY_ERROR : ''
  if (cents === null) return amountField.value?.focus()

  saving.value = true
  saveError.value = ''
  try {
    if (props.purchase) await replacePurchase(props.purchase.id, toData(cents))
    else await addPurchase(toData(cents))
    emit('close')
  } catch (cause) {
    saveError.value = errorMessage(cause)
  } finally {
    saving.value = false
  }
}

onMounted(() => amountField.value?.focus())
</script>

<template>
  <form
    :aria-label="purchase ? `Editar gasto: ${purchase.title}` : 'Novo gasto'"
    @submit.prevent="save"
    @keydown.esc.prevent.stop="emit('close')"
  >
    <div>
      <label :for="`${id}-amount`" class="label">Valor</label>
      <MoneyField
        ref="amountField"
        v-model="draft.amount"
        :input-id="`${id}-amount`"
        :error="amountError"
      />
    </div>
    <div>
      <label :for="`${id}-kind`" class="label">Tipo</label>
      <select :id="`${id}-kind`" v-model="draft.kind" class="field">
        <option v-for="{ value, label } in kinds" :key="value" :value="value">{{ label }}</option>
      </select>
    </div>

    <div v-if="canPickGame" class="wide">
      <label :for="`${id}-game`" class="label">Jogo</label>
      <select :id="`${id}-game`" v-model="draft.gameId" class="field" @change="onGamePicked">
        <option value="">Fora da biblioteca</option>
        <option v-for="item in sortedGames" :key="item.id" :value="item.id">
          {{ item.title }} ({{ item.platform }})
        </option>
      </select>
    </div>
    <div v-if="!linkedGame" class="wide">
      <label :for="`${id}-title`" class="label">Nome</label>
      <input
        :id="`${id}-title`"
        v-model="draft.title"
        class="field"
        required
        pattern=".*\S.*"
        title="Escreva um nome"
        maxlength="300"
        autocomplete="off"
        :placeholder="canPickGame ? 'Nome do jogo' : 'Ex.: Game Pass, PS Plus'"
      />
    </div>

    <div>
      <label :for="`${id}-date`" class="label">Data <span class="muted">(opcional)</span></label>
      <div class="date">
        <input
          :id="`${id}-date`"
          v-model="draft.date"
          type="date"
          class="field"
          min="1970-01-01"
          :max="maxDate"
        />
        <button
          v-if="draft.date !== maxDate"
          type="button"
          class="btn"
          @click="draft.date = maxDate"
        >
          Hoje
        </button>
      </div>
    </div>
    <div>
      <label :for="`${id}-store`" class="label">Loja <span class="muted">(opcional)</span></label>
      <StoreField v-model="draft.store" :input-id="`${id}-store`" />
    </div>
    <div>
      <label :for="`${id}-platform`" class="label">
        Plataforma <span class="muted">(opcional)</span>
      </label>
      <PlatformField v-model="draft.platform" :input-id="`${id}-platform`" />
    </div>
    <div>
      <label :for="`${id}-note`" class="label">
        Observação <span class="muted">(opcional)</span>
      </label>
      <input
        :id="`${id}-note`"
        v-model="draft.note"
        class="field"
        maxlength="300"
        autocomplete="off"
        placeholder="Ex.: promoção de fim de ano"
      />
    </div>

    <p v-if="saveError" class="form-error wide" role="alert">{{ saveError }}</p>
    <div class="actions wide">
      <button type="submit" class="btn btn--primary" :disabled="saving">
        {{ saving ? 'Salvando…' : 'Salvar' }}
      </button>
      <button type="button" class="btn" @click="emit('close')">Cancelar</button>
    </div>
  </form>
</template>

<style scoped>
form {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 18px;
  width: 100%;
  padding: 20px;
  border-radius: 10px;
  background: var(--surface-raised);
}

form > * {
  min-width: 0;
}

.wide {
  grid-column: 1 / -1;
}

.label .muted {
  font-weight: 500;
}

.date,
.actions {
  display: flex;
  gap: 8px;
}

.date .field {
  flex: 1;
  min-width: 0;
}

.btn:not(.btn--primary) {
  background: var(--line);
}

@media (max-width: 767px) {
  form {
    grid-template-columns: 1fr;
    padding: 16px;
  }
}
</style>
