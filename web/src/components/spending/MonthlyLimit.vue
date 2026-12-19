<script setup lang="ts">
import { CircleAlert } from '@lucide/vue'
import { computed, nextTick, ref, useTemplateRef } from 'vue'
import { errorMessage } from '@/api/client'
import { useSpending } from '@/composables/useSpending'
import { formatMoney, formatMoneyInput, MONEY_ERROR, parseMoney } from '@/lib/money'
import MoneyField from './MoneyField.vue'

const NEAR_LIMIT = 0.8

const props = defineProps<{ spent: number }>()

const { monthlyLimit, saveMonthlyLimit } = useSpending()

const editing = ref(false)
const saving = ref(false)
const amount = ref('')
const error = ref('')
const amountField = useTemplateRef('amountField')
const editButton = useTemplateRef('editButton')

const progress = computed(() => {
  const limit = monthlyLimit.value
  if (limit === null) return null
  const ratio = props.spent / limit
  return {
    limit,
    width: `${Math.min(ratio, 1) * 100}%`,
    isWarning: ratio >= NEAR_LIMIT,
    message: describe(limit - props.spent, ratio),
  }
})

function describe(left: number, ratio: number): string {
  if (left < 0) return `Passou ${formatMoney(-left)} do limite.`
  if (left === 0) return 'Você chegou ao limite deste mês.'
  const remaining = `Ainda cabem ${formatMoney(left)}.`
  return ratio >= NEAR_LIMIT ? `Perto do limite. ${remaining}` : remaining
}

async function startEditing() {
  amount.value = monthlyLimit.value === null ? '' : formatMoneyInput(monthlyLimit.value)
  error.value = ''
  editing.value = true
  await nextTick()
  amountField.value?.focus()
}

async function stopEditing() {
  editing.value = false
  await nextTick()
  editButton.value?.focus()
}

function saveTyped() {
  const cents = parseMoney(amount.value)
  if (cents) return save(cents)
  error.value = cents === 0 ? 'O limite precisa ser maior que zero.' : MONEY_ERROR
  amountField.value?.focus()
}

async function save(cents: number | null) {
  if (saving.value) return
  saving.value = true
  try {
    await saveMonthlyLimit(cents)
    await stopEditing()
  } catch (cause) {
    error.value = errorMessage(cause)
  } finally {
    saving.value = false
  }
}
</script>

<template>
  <form v-if="editing" @submit.prevent="saveTyped" @keydown.esc="stopEditing">
    <label for="limit" class="label">Limite por mês</label>
    <div class="fields">
      <MoneyField
        ref="amountField"
        v-model="amount"
        class="amount"
        input-id="limit"
        :error="error"
      />
      <button type="submit" class="btn btn--primary" :disabled="saving">Salvar</button>
      <button
        v-if="monthlyLimit !== null"
        type="button"
        class="btn"
        :disabled="saving"
        @click="save(null)"
      >
        Remover limite
      </button>
      <button type="button" class="btn btn--quiet" @click="stopEditing">Cancelar</button>
    </div>
  </form>

  <div v-else-if="progress" :class="{ warning: progress.isWarning }">
    <div class="meter" aria-hidden="true"><span :style="{ width: progress.width }" /></div>
    <div class="line">
      <p role="status">
        <CircleAlert v-if="progress.isWarning" aria-hidden="true" />
        {{ progress.message }}
      </p>
      <button ref="editButton" type="button" class="edit" @click="startEditing">
        Limite de {{ formatMoney(progress.limit) }}<span class="sr-only">: mudar</span>
      </button>
    </div>
  </div>

  <button v-else ref="editButton" type="button" class="edit" @click="startEditing">
    Definir um limite por mês
  </button>
</template>

<style scoped>
.fields {
  display: flex;
  flex-wrap: wrap;
  align-items: flex-start;
  gap: 8px;
}

.amount {
  flex: 0 1 180px;
}

.meter {
  height: 8px;
  overflow: hidden;
  border-radius: 4px;
  background: color-mix(in srgb, var(--accent) 22%, var(--bg));
}

.meter span {
  display: block;
  height: 100%;
  border-radius: 4px;
  background: var(--accent);
  transition: width 0.4s var(--ease-out);
}

.warning .meter {
  background: color-mix(in srgb, var(--warning) 22%, var(--bg));
}

.warning .meter span {
  background: var(--warning);
}

.line {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  justify-content: space-between;
  gap: 0 16px;
}

.line p {
  display: flex;
  align-items: center;
  gap: 8px;
}

.line svg {
  flex: none;
  width: 18px;
  height: 18px;
  color: var(--warning);
}

.edit {
  min-height: 44px;
  color: var(--text-muted);
  text-decoration: underline;
  text-underline-offset: 3px;
}

.edit:hover {
  color: var(--text);
}
</style>
