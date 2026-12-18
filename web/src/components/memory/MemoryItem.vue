<script setup lang="ts">
import { Pencil, Trash2 } from '@lucide/vue'
import { nextTick, ref, useTemplateRef } from 'vue'
import { errorMessage } from '@/api/client'
import type { Memory } from '@/api/types'
import ConfirmButton from '@/components/ui/ConfirmButton.vue'
import { useMemories } from '@/composables/useMemories'
import { useToasts } from '@/composables/useToasts'
import { formatDate } from '@/lib/format'

const props = defineProps<{ memory: Memory }>()

const { updateMemory, removeMemory } = useMemories()
const { notifyError } = useToasts()

const editing = ref(false)
const busy = ref(false)
const draft = ref('')
const editor = useTemplateRef('editor')
const editButton = useTemplateRef('editButton')

async function startEditing() {
  draft.value = props.memory.content
  editing.value = true
  await nextTick()
  editor.value?.focus()
}

async function stopEditing() {
  editing.value = false
  await nextTick()
  editButton.value?.focus()
}

async function save() {
  const content = draft.value.trim()
  if (!content || busy.value) return
  if (content === props.memory.content) return stopEditing()
  busy.value = true
  try {
    await updateMemory(props.memory.id, content)
    await stopEditing()
  } catch (cause) {
    notifyError(`A memória não foi salva. ${errorMessage(cause)}`)
  } finally {
    busy.value = false
  }
}

async function remove() {
  busy.value = true
  try {
    await removeMemory(props.memory.id)
  } catch (cause) {
    notifyError(`A memória não foi apagada. ${errorMessage(cause)}`)
    busy.value = false
  }
}
</script>

<template>
  <li>
    <form v-if="editing" @submit.prevent="save" @keydown.esc="stopEditing">
      <textarea
        ref="editor"
        v-model="draft"
        class="field"
        rows="2"
        maxlength="500"
        aria-label="Editar memória"
        @keydown.enter.exact.prevent="save"
      />
      <div class="actions">
        <button type="submit" class="btn btn--primary" :disabled="busy || !draft.trim()">
          {{ busy ? 'Salvando…' : 'Salvar' }}
        </button>
        <button type="button" class="btn" @click="stopEditing">Cancelar</button>
      </div>
    </form>
    <template v-else>
      <div class="text">
        <p>{{ memory.content }}</p>
        <p class="origin muted">
          {{ memory.source === 'chat' ? 'Veio do chat' : 'Escrita por você' }} em
          {{ formatDate(memory.created_at) }}
        </p>
      </div>
      <button
        ref="editButton"
        type="button"
        class="icon-btn"
        :aria-label="`Editar: ${memory.content}`"
        @click="startEditing"
      >
        <Pencil aria-hidden="true" />
      </button>
      <ConfirmButton
        question="Apagar?"
        confirm-label="Apagar"
        :label="`Apagar: ${memory.content}`"
        trigger-class="icon-btn"
        @confirm="remove"
      >
        <Trash2 aria-hidden="true" />
      </ConfirmButton>
    </template>
  </li>
</template>

<style scoped>
li {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  justify-content: flex-end;
  gap: 4px;
  padding-block: 14px;
  border-bottom: 1px solid var(--line);
}

.text {
  flex: 1;
  min-width: 180px;
  overflow-wrap: anywhere;
}

.origin {
  font-size: 0.875rem;
}

form {
  flex: 1;
}

textarea {
  display: block;
  resize: vertical;
}

.actions {
  display: flex;
  gap: 8px;
  margin-top: 10px;
}
</style>
