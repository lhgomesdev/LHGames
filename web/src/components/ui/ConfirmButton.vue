<script setup lang="ts">
import { nextTick, ref, useTemplateRef } from 'vue'

defineProps<{ question: string; confirmLabel: string; label?: string; triggerClass?: string }>()
const emit = defineEmits<{ confirm: [] }>()

const asking = ref(false)
const trigger = useTemplateRef('trigger')
const cancelButton = useTemplateRef('cancelButton')

async function ask() {
  asking.value = true
  await nextTick()
  cancelButton.value?.focus()
}

async function close() {
  asking.value = false
  await nextTick()
  trigger.value?.focus()
}

async function confirm() {
  await close()
  emit('confirm')
}
</script>

<template>
  <div
    v-if="asking"
    class="confirm"
    role="group"
    :aria-label="question"
    @keydown.esc.prevent.stop="close"
  >
    <span>{{ question }}</span>
    <button type="button" class="btn btn--danger" @click="confirm">{{ confirmLabel }}</button>
    <button ref="cancelButton" type="button" class="btn" @click="close">Cancelar</button>
  </div>
  <button
    v-else
    ref="trigger"
    type="button"
    :class="triggerClass ?? 'btn btn--quiet'"
    :aria-label="label"
    @click="ask"
  >
    <slot />
  </button>
</template>

<style scoped>
.confirm {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 8px;
}

.confirm span {
  margin-right: 4px;
}
</style>
