<script setup lang="ts">
import { Download } from '@lucide/vue'
import { ref } from 'vue'
import type { CatalogGame, Game } from '@/api/types'
import BaseDialog from '@/components/ui/BaseDialog.vue'
import { useAddGame } from '@/composables/useAddGame'
import { useGameModal } from '@/composables/useGameModal'
import { useSteamImport } from '@/composables/useSteamImport'
import { useToasts } from '@/composables/useToasts'
import AddGameForm from './AddGameForm.vue'
import CatalogSearch from './CatalogSearch.vue'

const { closeAddGame } = useAddGame()
const { openGame } = useGameModal()
const { isAvailable, openSteamImport } = useSteamImport()
const { notify } = useToasts()

const query = ref('')
const picked = ref<CatalogGame | null>(null)
const step = ref<'search' | 'form'>('search')

function goToForm(game: CatalogGame | null) {
  picked.value = game
  step.value = 'form'
}

function goToSteam() {
  closeAddGame()
  openSteamImport()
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
      <template v-if="step === 'search'">
        <CatalogSearch v-model="query" @pick="goToForm" @manual="goToForm(null)" />
        <button v-if="isAvailable && !query.trim()" type="button" class="btn steam" @click="goToSteam">
          <Download aria-hidden="true" /> Importar da Steam
        </button>
      </template>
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
  font-size: 1.25rem;
  font-weight: 750;
}
.steam {
  margin-top: 24px;
}
</style>
