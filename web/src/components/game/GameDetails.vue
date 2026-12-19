<script setup lang="ts">
import { Minus, Plus, Trash2 } from '@lucide/vue'
import { computed, ref } from 'vue'
import type { Game } from '@/api/types'
import AchievementsSection from '@/components/achievements/AchievementsSection.vue'
import GameSpending from '@/components/spending/GameSpending.vue'
import ConfirmButton from '@/components/ui/ConfirmButton.vue'
import StarRating, { starsLabel } from '@/components/ui/StarRating.vue'
import { useGameModal } from '@/composables/useGameModal'
import { useLibrary } from '@/composables/useLibrary'
import { useSpending } from '@/composables/useSpending'
import { useToasts } from '@/composables/useToasts'
import { formatDate, formatHours, formatNumber } from '@/lib/format'
import { hoursToBeat } from '@/lib/status'
import GameArt from './GameArt.vue'
import NotesField from './NotesField.vue'
import PlatformField from './PlatformField.vue'
import StatusPicker from './StatusPicker.vue'

const props = defineProps<{ game: Game; titleId: string }>()

const { updateGame, removeGame } = useLibrary()
const { purchases, detachGame } = useSpending()
const { closeGame } = useGameModal()
const { notify } = useToasts()

const platformDraft = ref(props.game.platform)

const facts = computed(() => {
  const { release_year, genres, started_at, finished_at } = props.game
  const toBeat = hoursToBeat(props.game)
  return [
    release_year,
    genres.join(', '),
    toBeat && `${formatHours(toBeat)} para zerar`,
    started_at && `Começou em ${formatDate(started_at)}`,
    finished_at && `Zerou em ${formatDate(finished_at)}`,
  ].filter(Boolean)
})

const removeQuestion = computed(() => {
  const question = 'Remover da biblioteca? Horas, nota e anotações se perdem.'
  const hasPurchases = purchases.value.some(({ game_id }) => game_id === props.game.id)
  return hasPurchases ? `${question} Os gastos continuam no histórico.` : question
})

function setHours(hours: number) {
  const next = Math.max(0, Math.round(hours * 10) / 10)
  if (next !== props.game.hours_played) void updateGame(props.game.id, { hours_played: next })
}

function onHoursTyped(event: Event) {
  const input = event.target as HTMLInputElement
  const hours = Number(input.value.replace(',', '.'))
  if (input.value.trim() && Number.isFinite(hours)) setHours(hours)
  input.value = formatNumber(props.game.hours_played)
}

async function savePlatform() {
  const platform = platformDraft.value.trim()
  if (platform && platform !== props.game.platform) await updateGame(props.game.id, { platform })
  platformDraft.value = props.game.platform
}

async function remove() {
  const { id, title } = props.game
  closeGame()
  if (!(await removeGame(id))) return
  detachGame(id)
  notify(`${title} saiu da biblioteca.`)
}
</script>

<template>
  <div class="backdrop">
    <GameArt
      :title="game.title"
      :cover-url="game.cover_url"
      :backdrop-url="game.backdrop_url"
      variant="wide"
    />
  </div>

  <div class="content">
    <header>
      <div class="cover">
        <GameArt :title="game.title" :cover-url="game.cover_url" variant="poster" />
      </div>
      <div class="heading">
        <h2 :id="titleId">{{ game.title }}</h2>
        <ul class="facts">
          <li v-for="fact in facts" :key="String(fact)">{{ fact }}</li>
        </ul>
      </div>
    </header>

    <StatusPicker
      :model-value="game.status"
      @update:model-value="updateGame(game.id, { status: $event })"
    />

    <p v-if="game.summary" class="summary">{{ game.summary }}</p>

    <div class="fields">
      <div role="group" aria-labelledby="rating-label" class="rating-field">
        <p id="rating-label" class="label">
          Sua nota
          <span v-if="game.rating" class="stars-value">{{ starsLabel(game.rating) }}</span>
          <button
            v-if="game.rating"
            type="button"
            class="clear"
            @click="updateGame(game.id, { rating: null })"
          >
            Limpar
          </button>
        </p>
        <StarRating
          :model-value="game.rating"
          label="Sua nota"
          @update:model-value="updateGame(game.id, { rating: $event })"
        />
      </div>

      <div>
        <label for="hours" class="label">Horas jogadas</label>
        <div class="stepper">
          <button
            type="button"
            class="icon-btn"
            aria-label="Menos 1 hora"
            :disabled="game.hours_played === 0"
            @click="setHours(game.hours_played - 1)"
          >
            <Minus aria-hidden="true" />
          </button>
          <input
            id="hours"
            class="field"
            inputmode="decimal"
            autocomplete="off"
            :value="formatNumber(game.hours_played)"
            @change="onHoursTyped"
          />
          <button
            type="button"
            class="icon-btn"
            aria-label="Mais 1 hora"
            @click="setHours(game.hours_played + 1)"
          >
            <Plus aria-hidden="true" />
          </button>
        </div>
      </div>

      <div>
        <label for="platform" class="label">Plataforma</label>
        <PlatformField v-model="platformDraft" input-id="platform" @change="savePlatform" />
      </div>
    </div>

    <NotesField :game="game" />

    <GameSpending :game="game" />

    <AchievementsSection
      v-if="game.achievements"
      :game-id="game.id"
      :count="game.achievements"
    />

    <footer>
      <ConfirmButton
        :question="removeQuestion"
        confirm-label="Remover"
        @confirm="remove"
      >
        <Trash2 aria-hidden="true" /> Remover da biblioteca
      </ConfirmButton>
    </footer>
  </div>
</template>

<style scoped>
.backdrop {
  position: relative;
  height: clamp(200px, 44vh, 400px);
  overflow: hidden;
  border-radius: 10px 10px 0 0;
}

.backdrop::after {
  position: absolute;
  inset: 0;
  background: linear-gradient(transparent 35%, var(--surface));
  content: '';
}

.content {
  position: relative;
  display: grid;
  gap: 28px;
  padding: 0 clamp(16px, 4vw, 40px) 28px;
}

header {
  display: flex;
  align-items: flex-end;
  gap: 24px;
  margin-top: -110px;
}

.cover {
  flex: none;
  width: clamp(96px, 20vw, 150px);
  overflow: hidden;
  aspect-ratio: 3 / 4;
  border-radius: var(--radius);
  box-shadow: 0 10px 30px rgb(0 0 0 / 0.5);
}

.heading {
  min-width: 0;
}

h2 {
  font-size: clamp(1.5rem, 4vw, 2.5rem);
  font-weight: 800;
  font-stretch: 110%;
  letter-spacing: -0.02em;
  overflow-wrap: anywhere;
}

.facts {
  display: flex;
  flex-wrap: wrap;
  gap: 2px 18px;
  margin-top: 10px;
  color: var(--text-muted);
  font-size: 0.9375rem;
}

.summary {
  max-width: 68ch;
  line-height: 1.6;
}

.fields {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 24px;
}

.rating-field {
  grid-column: 1 / -1;
}

.stars-value {
  margin-left: 8px;
  color: var(--text-muted);
  font-weight: 500;
}

.clear {
  margin: -10px 0 -10px 8px;
  padding: 10px;
  color: var(--text-muted);
  font-size: 0.875rem;
  font-weight: 500;
  text-decoration: underline;
  text-underline-offset: 3px;
}

.stepper {
  display: flex;
  align-items: center;
  gap: 8px;
}

.stepper .field {
  width: 88px;
  text-align: center;
}

.stepper .icon-btn {
  background: var(--surface-raised);
  color: var(--text);
}

.stepper .icon-btn:disabled {
  opacity: 0.4;
}

footer {
  padding-top: 16px;
  border-top: 1px solid var(--line);
}

footer > .btn {
  margin-left: -18px;
}

@media (max-width: 767px) {
  .backdrop {
    border-radius: 0;
  }

  header {
    gap: 16px;
    margin-top: -80px;
  }

  .fields {
    grid-template-columns: 1fr;
  }
}
</style>
