<script setup lang="ts">
import type { ChatMessage } from '@/api/types'
import { useDevMode } from '@/composables/useDevMode'
import ChatTracePanel from './ChatTracePanel.vue'
import ProposalCard from './ProposalCard.vue'

defineProps<{ message: ChatMessage }>()
const { devMode } = useDevMode()
</script>

<template>
  <div class="message" :class="message.role">
    <p v-if="message.content">
      <span class="sr-only">{{ message.role === 'user' ? 'Você:' : 'IA:' }}</span>
      {{ message.content }}
    </p>
    <ChatTracePanel v-if="devMode && message.role === 'assistant'" :trace="message.trace" />
    <ProposalCard v-for="proposal in message.proposals" :key="proposal.id" :proposal="proposal" />
  </div>
</template>

<style scoped>
.message {
  display: grid;
  gap: 12px;
  min-width: 0;
  animation: appear 0.25s var(--ease-out);
}

p {
  max-width: 64ch;
  overflow-wrap: anywhere;
  line-height: 1.6;
  white-space: pre-line;
}

.user {
  justify-self: end;
  max-width: 82%;
  padding: 10px 16px;
  border-radius: 14px 14px 3px;
  background: var(--surface-raised);
}

@keyframes appear {
  from {
    opacity: 0;
    translate: 0 8px;
  }
}
</style>
