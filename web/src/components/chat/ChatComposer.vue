<script setup lang="ts">
import { ArrowUp, RotateCw } from '@lucide/vue'
import { nextTick, onMounted, useTemplateRef, watch } from 'vue'
import { useChat } from '@/composables/useChat'

const { draft, sending, sendError, send } = useChat()
const input = useTemplateRef('input')

function onEnter(event: KeyboardEvent) {
  // Enter que confirma um acento ou sugestão do teclado não envia.
  if (event.isComposing) return
  event.preventDefault()
  void send()
}

async function fitHeight() {
  await nextTick()
  const el = input.value
  if (!el) return
  el.style.height = 'auto'
  el.style.height = `${el.scrollHeight + 2}px`
}

watch(draft, fitHeight)
onMounted(fitHeight)
</script>

<template>
  <form class="composer" @submit.prevent="send()">
    <p v-if="sendError" class="error" role="alert">
      <span>{{ sendError }}</span>
      <button type="submit"><RotateCw aria-hidden="true" /> Tentar de novo</button>
    </p>
    <div class="box">
      <textarea
        ref="input"
        v-model="draft"
        class="field"
        rows="1"
        maxlength="4000"
        aria-label="Mensagem"
        placeholder="Escreva uma mensagem"
        @keydown.enter.exact="onEnter"
      />
      <button
        type="submit"
        class="send"
        aria-label="Enviar"
        :disabled="sending || !draft.trim()"
      >
        <ArrowUp aria-hidden="true" />
      </button>
    </div>
  </form>
</template>

<style scoped>
.composer {
  position: sticky;
  bottom: var(--bottom-nav-height);
  margin-inline: -8px;
  padding: 12px 8px 20px;
  background: linear-gradient(transparent, var(--bg) 20%);
}

.box {
  position: relative;
}

textarea {
  display: block;
  min-height: 54px;
  max-height: 200px;
  padding: 14px 60px 14px 16px;
  border-radius: 10px;
  background: var(--surface);
  resize: none;
}

.send {
  position: absolute;
  right: 6px;
  bottom: 5px;
  display: grid;
  place-items: center;
  width: 44px;
  height: 44px;
  border-radius: 8px;
  background: var(--accent);
  color: var(--accent-ink);
}

.send:disabled {
  background: var(--surface-raised);
  color: var(--text-muted);
}

.send svg {
  width: 20px;
}

.error {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  justify-content: space-between;
  gap: 0 16px;
  margin-bottom: 8px;
  color: var(--danger);
  font-size: 0.9375rem;
}

.error button {
  display: inline-flex;
  align-items: center;
  gap: 6px;
  min-height: 44px;
  font-weight: 650;
}

.error svg {
  width: 16px;
}
</style>
