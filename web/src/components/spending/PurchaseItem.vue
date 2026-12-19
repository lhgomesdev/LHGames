<script setup lang="ts">
import { Pencil, Trash2 } from '@lucide/vue'
import { computed, nextTick, ref, useTemplateRef } from 'vue'
import type { Game, Purchase } from '@/api/types'
import ConfirmButton from '@/components/ui/ConfirmButton.vue'
import { useGameModal } from '@/composables/useGameModal'
import { useSpending } from '@/composables/useSpending'
import { formatDay } from '@/lib/format'
import { formatMoney } from '@/lib/money'
import { kindLabel } from '@/lib/spending'
import PurchaseForm from './PurchaseForm.vue'

/** Dentro dos detalhes de um jogo, `game` dispensa repetir o nome dele. */
const props = defineProps<{ purchase: Purchase; game?: Game }>()

const { removePurchase } = useSpending()
const { openGame } = useGameModal()

const editing = ref(false)
const editButton = useTemplateRef('editButton')

const description = computed(() => {
  const { kind, amount_cents, title } = props.purchase
  return `${kindLabel(kind)}, ${title}, ${formatMoney(amount_cents)}`
})
const details = computed(() => {
  const { kind, store, platform, purchased_on } = props.purchase
  return [
    !props.game && kindLabel(kind),
    store,
    !props.game && platform,
    purchased_on ? formatDay(purchased_on) : 'Sem data',
  ]
    .filter(Boolean)
    .join(' · ')
})

async function stopEditing() {
  editing.value = false
  await nextTick()
  editButton.value?.focus()
}
</script>

<template>
  <li>
    <PurchaseForm v-if="editing" :purchase="purchase" :game="game" @close="stopEditing" />
    <template v-else>
      <div class="text">
        <p v-if="game" class="title">{{ kindLabel(purchase.kind) }}</p>
        <button
          v-else-if="purchase.game_id"
          type="button"
          class="title link"
          @click="openGame(purchase.game_id)"
        >
          {{ purchase.title }}
        </button>
        <p v-else class="title">{{ purchase.title }}</p>
        <p class="details muted">{{ details }}</p>
        <p v-if="purchase.note" class="details muted">{{ purchase.note }}</p>
      </div>
      <p class="amount">
        {{ purchase.amount_cents ? formatMoney(purchase.amount_cents) : 'De graça' }}
      </p>
      <div class="actions">
        <button
          ref="editButton"
          type="button"
          class="icon-btn"
          :aria-label="`Editar: ${description}`"
          @click="editing = true"
        >
          <Pencil aria-hidden="true" />
        </button>
        <ConfirmButton
          question="Apagar?"
          confirm-label="Apagar"
          :label="`Apagar: ${description}`"
          trigger-class="icon-btn"
          @confirm="removePurchase(purchase.id)"
        >
          <Trash2 aria-hidden="true" />
        </ConfirmButton>
      </div>
    </template>
  </li>
</template>

<style scoped>
li {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  justify-content: flex-end;
  gap: 4px 12px;
  padding-block: 10px;
  border-bottom: 1px solid var(--line);
}

.text {
  flex: 1;
  min-width: 150px;
  overflow-wrap: anywhere;
}

.title {
  display: -webkit-box;
  overflow: hidden;
  font-weight: 650;
  text-align: left;
  -webkit-box-orient: vertical;
  -webkit-line-clamp: 3;
}

.link:hover {
  text-decoration: underline;
  text-underline-offset: 3px;
}

.details {
  font-size: 0.875rem;
}

.amount {
  font-weight: 650;
  font-variant-numeric: tabular-nums;
}

.actions {
  display: flex;
  flex-wrap: wrap;
  justify-content: flex-end;
}

@media (max-width: 767px) {
  li {
    column-gap: 4px;
  }
}
</style>
