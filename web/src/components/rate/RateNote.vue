<script setup lang="ts">
import { onMounted, useId, useTemplateRef } from 'vue'

defineProps<{ title: string }>()
const emit = defineEmits<{ close: [] }>()
const note = defineModel<string>({ required: true })

const inputId = useId()
const input = useTemplateRef('input')
onMounted(() => input.value?.focus())
</script>

<template>
  <div class="note" @keydown.esc.prevent.stop="emit('close')">
    <label :for="inputId" class="label">
      O que achou? <span class="muted">{{ title }}</span>
    </label>
    <textarea
      :id="inputId"
      ref="input"
      v-model="note"
      class="field"
      placeholder="Uma frase já ajuda nas sugestões"
    />
    <button type="button" class="btn" @click="emit('close')">Pronto</button>
  </div>
</template>

<style scoped>
.note {
  position: absolute;
  z-index: 20;
  inset: 0 0 18px;
  display: flex;
  flex-direction: column;
  gap: 10px;
  padding: 16px;
  border-radius: 12px;
  background: var(--surface-raised);
  box-shadow: 0 8px 24px rgb(0 0 0 / 0.45);
}

.label {
  margin: 0;
  font-size: 1.0625rem;
}

.label span {
  display: block;
  overflow: hidden;
  font-size: 0.9375rem;
  font-weight: 500;
  text-overflow: ellipsis;
  white-space: nowrap;
}

textarea {
  flex: 1;
  min-height: 0;
  resize: none;
}

.btn {
  align-self: flex-end;
  background: var(--text);
  color: var(--bg);
}

.btn:hover:not(:disabled) {
  background: #d9dbd8;
}
</style>
