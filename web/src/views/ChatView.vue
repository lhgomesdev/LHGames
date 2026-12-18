<script setup lang="ts">
import { Bug, Trash2 } from '@lucide/vue'
import { nextTick, onMounted, useTemplateRef, watch } from 'vue'
import ChatComposer from '@/components/chat/ChatComposer.vue'
import ChatMessageItem from '@/components/chat/ChatMessageItem.vue'
import ConfirmButton from '@/components/ui/ConfirmButton.vue'
import StateMessage from '@/components/ui/StateMessage.vue'
import { useChat } from '@/composables/useChat'
import { useDevMode } from '@/composables/useDevMode'
import { useLibrary } from '@/composables/useLibrary'
import { useServer } from '@/composables/useServer'

const SUGGESTIONS = [
  'Comprei Hades no PC e quero jogar depois',
  'Zerei um jogo, atualiza pra mim',
  'O que combina com uma noite curta?',
  'Não gosto de jogo com muito texto',
]

const { messages, state, error, sending, load, send, clear } = useChat()
const { ensureLoaded } = useLibrary()
const { health } = useServer()
const { devMode } = useDevMode()

const end = useTemplateRef('end')

async function scrollToEnd() {
  await nextTick()
  end.value?.scrollIntoView({ block: 'end' })
}

watch([() => messages.value.length, sending], scrollToEnd)
onMounted(() => {
  // As propostas de atualização comparam com o estado atual do jogo.
  void ensureLoaded()
  void load().then(scrollToEnd)
})
</script>

<template>
  <div class="chat">
    <header>
      <h1 class="page-title">Chat</h1>
      <div class="actions">
        <button
          type="button"
          class="btn btn--quiet dev"
          :aria-pressed="devMode"
          title="Mostra as ferramentas que a IA usou em cada resposta"
          @click="devMode = !devMode"
        >
          <Bug aria-hidden="true" /> Modo dev
        </button>
        <ConfirmButton
          v-if="messages.length && !sending"
          question="Apagar a conversa?"
          confirm-label="Apagar"
          @confirm="clear"
        >
          <Trash2 aria-hidden="true" /> Limpar
        </ConfirmButton>
      </div>
    </header>

    <aside v-if="health && !health.ai" class="offline">
      <h2>O chat ainda não está ligado</h2>
      <p>
        Falta configurar a chave da IA no servidor. O resto funciona normalmente: biblioteca,
        memórias e até o “O que jogo hoje?”, que escolhe pelos dados dos seus jogos.
      </p>
    </aside>

    <div class="log">
      <div v-if="state === 'loading'" aria-busy="true" class="loading">
        <p class="sr-only" role="status">Carregando a conversa</p>
        <div class="skeleton own" />
        <div class="skeleton" />
        <div class="skeleton own" />
      </div>
      <StateMessage
        v-else-if="state === 'error'"
        title="A conversa não carregou"
        :message="error"
        :retry="load"
      />
      <StateMessage
        v-else-if="!messages.length && health?.ai"
        title="Conte o que anda jogando"
        message="Dá para adicionar e atualizar jogos conversando, ou pedir uma sugestão. Nada muda na biblioteca sem você confirmar."
      >
        <button
          v-for="suggestion in SUGGESTIONS"
          :key="suggestion"
          type="button"
          class="chip suggestion"
          @click="send(suggestion)"
        >
          {{ suggestion }}
        </button>
      </StateMessage>

      <div role="log" aria-live="polite" aria-label="Conversa" class="messages">
        <ChatMessageItem v-for="message in messages" :key="message.id" :message="message" />
        <p v-if="sending" class="pending">
          <span class="sr-only">A IA está respondendo</span>
          <i v-for="index in 3" :key="index" aria-hidden="true" />
        </p>
      </div>
      <div ref="end" class="end" />
    </div>

    <ChatComposer v-if="health?.ai" />
  </div>
</template>

<style scoped>
.chat {
  display: flex;
  flex-direction: column;
  width: min(100%, calc(800px + var(--gutter) * 2));
  min-height: calc(100dvh - var(--bottom-nav-height));
  margin-inline: auto;
  padding: calc(var(--nav-height) + 24px) var(--gutter) 0;
}

header {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  justify-content: space-between;
  gap: 8px;
  min-height: 44px;
}

.actions {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
}

.dev[aria-pressed='true'] {
  color: var(--accent);
}

.log {
  flex: 1;
  padding-block: 24px;
}

.messages {
  display: grid;
  gap: 20px;
}

/* A rolagem até o fim precisa descontar a caixa de texto fixa na base. */
.end {
  scroll-margin-bottom: 140px;
}

.suggestion {
  min-height: 44px;
  text-align: left;
  white-space: normal;
}

.loading {
  display: grid;
  gap: 16px;
}

.loading .skeleton {
  width: 70%;
  height: 72px;
}

.loading .own {
  justify-self: end;
  width: 45%;
  height: 44px;
}

.pending {
  display: flex;
  align-items: center;
  gap: 6px;
  height: 28px;
}

.pending i {
  width: 8px;
  height: 8px;
  border-radius: 50%;
  background: var(--accent);
  animation: pulse 1.2s ease-in-out infinite;
}

.pending i:nth-of-type(2) {
  animation-delay: 0.15s;
}

.pending i:nth-of-type(3) {
  animation-delay: 0.3s;
}

.offline {
  margin-top: 24px;
  padding: 24px;
  border-radius: 8px;
  background: var(--surface);
}

.offline h2 {
  margin-bottom: 8px;
  font-size: 1.25rem;
}
</style>
