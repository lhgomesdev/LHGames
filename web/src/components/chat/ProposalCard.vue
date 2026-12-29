<script setup lang="ts">
import { Check, X } from '@lucide/vue'
import { computed, ref } from 'vue'
import type { Proposal } from '@/api/types'
import { useChat } from '@/composables/useChat'
import ProposalAddGame from './ProposalAddGame.vue'
import ProposalAddPurchase from './ProposalAddPurchase.vue'
import ProposalSaveMemory from './ProposalSaveMemory.vue'
import ProposalUpdateGame from './ProposalUpdateGame.vue'

const props = defineProps<{ proposal: Proposal }>()

const COPY = {
  add_game: { title: 'Adicionar à biblioteca', confirm: 'Adicionar', done: 'Adicionado' },
  update_game: { title: 'Atualizar jogo', confirm: 'Atualizar', done: 'Atualizado' },
  add_purchase: { title: 'Registrar gasto', confirm: 'Registrar', done: 'Registrado' },
  save_memory: { title: 'Guardar na memória', confirm: 'Salvar', done: 'Salvo na memória' },
}

const { confirmProposal, dismissProposal } = useChat()

const payload = ref(props.proposal.payload)
const valid = ref(true)
const busy = ref(false)
const pending = computed(() => props.proposal.status === 'pending')

async function resolve(action: () => Promise<void>) {
  busy.value = true
  await action()
  busy.value = false
}
</script>

<template>
  <section class="proposal" :class="proposal.status" :aria-label="COPY[proposal.kind].title">
    <h3>{{ COPY[proposal.kind].title }}</h3>

    <ProposalAddGame
      v-if="proposal.kind === 'add_game'"
      :payload="proposal.payload"
      :editable="pending"
      @change="payload = $event"
      @valid="valid = $event"
    />
    <ProposalUpdateGame
      v-else-if="proposal.kind === 'update_game'"
      :payload="proposal.payload"
      :pending="pending"
    />
    <ProposalAddPurchase
      v-else-if="proposal.kind === 'add_purchase'"
      :payload="proposal.payload"
    />
    <ProposalSaveMemory
      v-else
      :payload="proposal.payload"
      :editable="pending"
      @change="payload = $event"
      @valid="valid = $event"
    />

    <div v-if="pending" class="actions">
      <button
        type="button"
        class="btn btn--primary"
        :disabled="busy || !valid"
        @click="resolve(() => confirmProposal(proposal, payload))"
      >
        {{ COPY[proposal.kind].confirm }}
      </button>
      <button
        type="button"
        class="btn"
        :disabled="busy"
        @click="resolve(() => dismissProposal(proposal))"
      >
        Ignorar
      </button>
    </div>
    <p v-else class="outcome">
      <component :is="proposal.status === 'confirmed' ? Check : X" aria-hidden="true" />
      {{ proposal.status === 'confirmed' ? COPY[proposal.kind].done : 'Ignorado' }}
    </p>
  </section>
</template>

<style scoped>
.proposal {
  width: min(100%, 520px);
  padding: 18px 20px;
  border: 1px solid var(--line);
  background: var(--surface);
}

h3 {
  margin-bottom: 14px;
  color: var(--text-muted);
  font-size: 0.9375rem;
  font-weight: 600;
}

.dismissed {
  background: transparent;
}

.actions {
  display: flex;
  gap: 8px;
  margin-top: 18px;
}

.outcome {
  display: flex;
  align-items: center;
  gap: 8px;
  margin-top: 14px;
  color: var(--text-muted);
  font-weight: 600;
}

.outcome svg {
  width: 18px;
}

.confirmed .outcome {
  color: var(--accent);
}
</style>
