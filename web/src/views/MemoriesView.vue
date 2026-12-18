<script setup lang="ts">
import { ref } from 'vue'
import { errorMessage } from '@/api/client'
import MemoryItem from '@/components/memory/MemoryItem.vue'
import StateMessage from '@/components/ui/StateMessage.vue'
import { useMemories } from '@/composables/useMemories'

const { memories, state, error, load, createMemory } = useMemories()

const draft = ref('')
const saving = ref(false)
const saveError = ref('')

async function add() {
  const content = draft.value.trim()
  if (!content || saving.value) return
  saving.value = true
  saveError.value = ''
  try {
    await createMemory(content)
    draft.value = ''
  } catch (cause) {
    saveError.value = errorMessage(cause)
  } finally {
    saving.value = false
  }
}

void load()
</script>

<template>
  <div class="page">
    <h1 class="page-title">Memórias</h1>
    <p class="intro muted">
      O que a IA sabe do seu gosto na hora de sugerir um jogo. Só entra aqui o que você aprova.
    </p>

    <form @submit.prevent="add">
      <label for="memory" class="sr-only">Nova memória</label>
      <input
        id="memory"
        v-model="draft"
        class="field"
        maxlength="500"
        autocomplete="off"
        placeholder="Ex.: não curto jogos de terror"
      />
      <button type="submit" class="btn btn--primary" :disabled="saving || !draft.trim()">
        {{ saving ? 'Salvando…' : 'Guardar' }}
      </button>
    </form>
    <p v-if="saveError" class="form-error" role="alert">{{ saveError }}</p>

    <div v-if="state === 'loading'" class="list" aria-busy="true">
      <p class="sr-only" role="status">Carregando memórias</p>
      <div v-for="index in 4" :key="index" class="skeleton" />
    </div>
    <StateMessage
      v-else-if="state === 'error'"
      title="As memórias não carregaram"
      :message="error"
      :retry="load"
    />
    <ul v-else-if="memories.length" class="list">
      <MemoryItem v-for="memory in memories" :key="memory.id" :memory="memory" />
    </ul>
    <StateMessage
      v-else
      title="Nenhuma memória ainda"
      message="Escreva algo que valha para qualquer escolha, como quanto tempo costuma jogar ou o que te faz largar um jogo. O chat também sugere memórias durante a conversa."
    />
  </div>
</template>

<style scoped>
.page {
  max-width: calc(760px + var(--gutter) * 2);
  margin-inline: auto;
}

.intro {
  margin-top: 8px;
}

form {
  display: flex;
  gap: 10px;
  margin-top: 28px;
}

.form-error {
  margin-top: 10px;
}

.list {
  margin-top: 28px;
}

.list .skeleton {
  height: 60px;
  margin-bottom: 10px;
}
</style>
