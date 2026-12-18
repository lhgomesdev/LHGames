<script setup lang="ts">
import { onBeforeUnmount, ref, watch } from 'vue'
import type { Game } from '@/api/types'
import { useLibrary } from '@/composables/useLibrary'

const AUTOSAVE_DELAY_MS = 800

const props = defineProps<{ game: Game }>()
const { updateGame } = useLibrary()

const draft = ref(props.game.notes)
const state = ref<'idle' | 'saving' | 'saved' | 'failed'>('idle')
let savedNotes = props.game.notes
let timer: ReturnType<typeof setTimeout> | undefined

watch(draft, () => {
  state.value = 'idle'
  clearTimeout(timer)
  timer = setTimeout(save, AUTOSAVE_DELAY_MS)
})

async function save() {
  clearTimeout(timer)
  const notes = draft.value
  if (notes === savedNotes) return
  savedNotes = notes
  state.value = 'saving'
  const saved = await updateGame(props.game.id, { notes })
  if (!saved) savedNotes = props.game.notes
  if (draft.value === notes) state.value = saved ? 'saved' : 'failed'
}

onBeforeUnmount(save)
</script>

<template>
  <div>
    <div class="top">
      <label for="notes" class="label">Anotações</label>
      <span class="status" role="status">
        <template v-if="state === 'saving'">Salvando…</template>
        <template v-else-if="state === 'saved'">Salvo</template>
        <button v-else-if="state === 'failed'" type="button" @click="save">
          Não salvou. Tentar de novo
        </button>
      </span>
    </div>
    <textarea
      id="notes"
      v-model="draft"
      class="field"
      rows="4"
      placeholder="Onde parou, o que achou, com quem jogar…"
      @blur="save"
    />
  </div>
</template>

<style scoped>
.top {
  display: flex;
  justify-content: space-between;
}

.status {
  color: var(--text-muted);
  font-size: 0.875rem;
}

.status button {
  color: var(--danger);
  text-decoration: underline;
  text-underline-offset: 3px;
}

textarea {
  display: block;
  resize: vertical;
}
</style>
