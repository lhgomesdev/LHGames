<script setup lang="ts">
import { ref } from 'vue'
import type { CatalogGame, Game } from '@/api/types'
import BaseDialog from '@/components/ui/BaseDialog.vue'
import { useAddGame } from '@/composables/useAddGame'
import { useGameModal } from '@/composables/useGameModal'
import { useToasts } from '@/composables/useToasts'
import AddGameForm from './AddGameForm.vue'
import CatalogSearch from './CatalogSearch.vue'

const { closeAddGame } = useAddGame()
const { openGame } = useGameModal()
const { notify } = useToasts()

const query = ref('')
const picked = ref<CatalogGame | null>(null)
const step = ref<'search' | 'form'>('search')

function goToForm(game: CatalogGame | null) {
  picked.value = game
  step.value = 'form'
}

function onSaved(game: Game) {
  closeAddGame()
  notify(`${game.title} entrou na biblioteca.`, { label: 'Ver', run: () => openGame(game.id) })
}
</script>

<template>
  <BaseDialog labelledby="add-title" width="620px" @close="closeAddGame">
    <div class="body">
      <h2 id="add-title">Adicionar jogo</h2>
      <CatalogSearch
        v-if="step === 'search'"
        v-model="query"
        @pick="goToForm"
        @manual="goToForm(null)"
      />
      <AddGameForm
        v-else
        :catalog-game="picked"
        :initial-title="query.trim()"
        @back="step = 'search'"
        @saved="onSaved"
      />
    </div>
  </BaseDialog>
</template>

<style scoped>
.body {
  min-height: 420px;
  padding: 24px clamp(16px, 4vw, 32px) 32px;
}

h2 {
  margin-bottom: 20px;
  padding-right: 48px;
  font-size: 1.5rem;
  font-weight: 750;
}
</style>
