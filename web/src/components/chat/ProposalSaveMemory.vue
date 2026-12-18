<script setup lang="ts">
import { Pencil } from '@lucide/vue'
import { nextTick, ref, useTemplateRef, watch } from 'vue'

const props = defineProps<{ payload: { content: string }; editable: boolean }>()
const emit = defineEmits<{ change: [payload: { content: string }]; valid: [valid: boolean] }>()

const editing = ref(false)
const draft = ref(props.payload.content)
const editor = useTemplateRef('editor')

async function edit() {
  editing.value = true
  await nextTick()
  editor.value?.focus()
}

watch(draft, (text) => {
  const content = text.trim()
  emit('change', { content })
  emit('valid', Boolean(content))
})
</script>

<template>
  <textarea
    v-if="editable && editing"
    ref="editor"
    v-model="draft"
    class="field"
    rows="3"
    maxlength="500"
    aria-label="Texto da memória"
  />
  <div v-else class="memory">
    <p>{{ payload.content }}</p>
    <button v-if="editable" type="button" class="btn btn--quiet" @click="edit">
      <Pencil aria-hidden="true" /> Editar
    </button>
  </div>
</template>

<style scoped>
textarea {
  display: block;
  resize: vertical;
}

.memory {
  display: flex;
  align-items: flex-start;
  justify-content: space-between;
  gap: 12px;
}

p {
  font-size: 1.0625rem;
  font-weight: 550;
  overflow-wrap: anywhere;
}

.btn {
  margin: -10px -12px 0 0;
}
</style>
