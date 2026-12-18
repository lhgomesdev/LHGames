<script setup lang="ts">
import { ArrowLeft, LoaderCircle } from '@lucide/vue'
import { onMounted, reactive, ref, useTemplateRef } from 'vue'
import { errorMessage } from '@/api/client'
import type { CatalogGame, Game, GameStatus } from '@/api/types'
import GameArt from '@/components/game/GameArt.vue'
import PlatformField from '@/components/game/PlatformField.vue'
import StatusPicker from '@/components/game/StatusPicker.vue'
import { useLibrary } from '@/composables/useLibrary'

const props = defineProps<{ catalogGame: CatalogGame | null; initialTitle: string }>()
const emit = defineEmits<{ back: []; saved: [game: Game] }>()

const { platforms: usedPlatforms, createGame } = useLibrary()

const suggestedPlatforms = props.catalogGame?.platforms ?? []

/** A plataforma que você mais usa, se o jogo saiu para ela; ou a única que existe. */
function guessPlatform(): string {
  if (suggestedPlatforms.length === 1) return suggestedPlatforms[0]!
  return usedPlatforms.value.find((platform) => suggestedPlatforms.includes(platform)) ?? ''
}

const form = reactive({
  title: props.catalogGame?.title ?? props.initialTitle,
  platform: guessPlatform(),
  status: 'backlog' as GameStatus,
  hoursToBeat: '',
})
const saving = ref(false)
const error = ref('')
const backButton = useTemplateRef('backButton')

function readHours(): number | null {
  const hours = Number(form.hoursToBeat.replace(',', '.'))
  return form.hoursToBeat.trim() && hours >= 0 ? hours : null
}

async function save() {
  const title = form.title.trim()
  const platform = form.platform.trim()
  if (!title || !platform) {
    error.value = title ? 'Escolha a plataforma.' : 'Dê um nome ao jogo.'
    return
  }
  saving.value = true
  error.value = ''
  const { catalogGame } = props
  try {
    const game = await createGame({
      title,
      platform,
      status: form.status,
      igdb_id: catalogGame?.igdb_id ?? null,
      cover_url: catalogGame?.cover_url ?? null,
      backdrop_url: catalogGame?.backdrop_url ?? null,
      summary: catalogGame?.summary ?? null,
      genres: catalogGame?.genres ?? [],
      release_year: catalogGame?.release_year ?? null,
      hours_to_beat: catalogGame?.hours_to_beat ?? readHours(),
      hours_played: 0,
      rating: null,
      notes: '',
    })
    emit('saved', game)
  } catch (cause) {
    error.value = errorMessage(cause)
  } finally {
    saving.value = false
  }
}

onMounted(() => backButton.value?.focus())
</script>

<template>
  <form @submit.prevent="save">
    <button ref="backButton" type="button" class="btn btn--quiet back" @click="emit('back')">
      <ArrowLeft aria-hidden="true" /> Voltar à busca
    </button>

    <div class="game">
      <div class="cover">
        <GameArt
          :title="form.title.trim() || 'Novo jogo'"
          :cover-url="catalogGame?.cover_url"
          variant="poster"
        />
      </div>
      <div v-if="catalogGame" class="about">
        <h3>{{ catalogGame.title }}</h3>
        <p class="muted">
          {{ [catalogGame.release_year, catalogGame.genres.join(', ')].filter(Boolean).join(' · ') }}
        </p>
        <p v-if="catalogGame.summary" class="summary">{{ catalogGame.summary }}</p>
      </div>
      <div v-else class="manual">
        <div>
          <label for="add-name" class="label">Nome</label>
          <input
            id="add-name"
            v-model="form.title"
            class="field"
            maxlength="300"
            autocomplete="off"
          />
        </div>
        <div>
          <label for="add-hours" class="label">Horas para zerar (opcional)</label>
          <input
            id="add-hours"
            v-model="form.hoursToBeat"
            class="field hours"
            inputmode="decimal"
            autocomplete="off"
          />
        </div>
      </div>
    </div>

    <div>
      <label for="add-platform" class="label">Plataforma</label>
      <div v-if="suggestedPlatforms.length" class="platforms">
        <button
          v-for="name in suggestedPlatforms"
          :key="name"
          type="button"
          class="chip"
          :aria-pressed="form.platform === name"
          @click="form.platform = name"
        >
          {{ name }}
        </button>
      </div>
      <PlatformField v-model="form.platform" input-id="add-platform" />
    </div>

    <div>
      <p class="label">Status</p>
      <StatusPicker v-model="form.status" />
    </div>

    <p v-if="error" class="form-error" role="alert">{{ error }}</p>
    <button type="submit" class="btn btn--primary submit" :disabled="saving">
      <LoaderCircle v-if="saving" class="spin" aria-hidden="true" />
      {{ saving ? 'Salvando…' : 'Adicionar à biblioteca' }}
    </button>
  </form>
</template>

<style scoped>
form {
  display: grid;
  gap: 24px;
}

.back {
  justify-self: start;
  margin: -8px 0 -8px -18px;
}

.game {
  display: flex;
  gap: 20px;
}

.cover {
  flex: none;
  align-self: start;
  width: 120px;
  overflow: hidden;
  aspect-ratio: 3 / 4;
  border-radius: var(--radius);
}

.about {
  min-width: 0;
}

h3 {
  margin-bottom: 6px;
  font-size: 1.25rem;
  font-weight: 700;
}

.summary {
  display: -webkit-box;
  margin-top: 10px;
  overflow: hidden;
  font-size: 0.9375rem;
  -webkit-box-orient: vertical;
  -webkit-line-clamp: 3;
}

.manual {
  display: grid;
  flex: 1;
  align-content: start;
  gap: 16px;
  min-width: 0;
}

.hours {
  max-width: 120px;
}

.platforms {
  display: flex;
  flex-wrap: wrap;
  gap: 8px;
  margin-bottom: 12px;
}

.submit {
  min-height: 50px;
}
</style>
