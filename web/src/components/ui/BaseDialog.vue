<script setup lang="ts">
import { X } from '@lucide/vue'
import { onBeforeUnmount, onMounted, ref, useTemplateRef } from 'vue'
import ToastHost from './ToastHost.vue'

defineProps<{ labelledby: string; width?: string }>()
const emit = defineEmits<{ close: [] }>()

const dialog = useTemplateRef('dialog')
const pressedBackdrop = ref(false)

onMounted(() => dialog.value?.showModal())
// Fechar antes de sair do DOM devolve o foco a quem abriu.
onBeforeUnmount(() => dialog.value?.close())

// Só fecha se o clique começou fora: arrastar uma seleção de texto para fora não conta.
function onClick(event: MouseEvent) {
  if (pressedBackdrop.value && event.target === dialog.value) emit('close')
}
</script>

<template>
  <dialog
    ref="dialog"
    :aria-labelledby="labelledby"
    @cancel.prevent="emit('close')"
    @pointerdown="pressedBackdrop = $event.target === dialog"
    @click="onClick"
  >
    <div class="panel" :style="{ maxWidth: width ?? '560px' }">
      <div class="close">
        <button type="button" class="icon-btn" aria-label="Fechar" @click="emit('close')">
          <X aria-hidden="true" />
        </button>
      </div>
      <slot />
    </div>
    <!-- O modal deixa o resto da página inerte, inclusive os avisos: aqui dentro eles funcionam. -->
    <ToastHost />
  </dialog>
</template>

<style scoped>
dialog {
  width: 100%;
  max-width: none;
  height: 100dvh;
  max-height: none;
  padding: clamp(16px, 5vh, 56px) 16px;
  overflow-y: auto;
  overscroll-behavior: contain;
  border: 0;
  background: transparent;
  color: inherit;
}

dialog::backdrop {
  background: rgb(4 5 6 / 0.82);
  animation: fade 0.2s;
}

.panel {
  position: relative;
  margin-inline: auto;
  border: 1px solid var(--line-strong);
  background: var(--surface);
  animation: rise 0.28s var(--ease-out);
}

.close {
  position: sticky;
  z-index: 2;
  top: 0;
  height: 0;
  text-align: right;
}

.close .icon-btn {
  margin: 12px;
  background: var(--bg);
  color: var(--text);
}

@keyframes fade {
  from {
    opacity: 0;
  }
}

@keyframes rise {
  from {
    opacity: 0;
    translate: 0 16px;
    scale: 0.98;
  }
}

@media (max-width: 767px) {
  dialog {
    padding: 0;
    background: var(--surface);
  }

  .panel {
    min-height: 100%;
    border: 0;
  }
}
</style>
