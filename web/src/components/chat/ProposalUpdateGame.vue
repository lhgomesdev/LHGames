<script setup lang="ts">
import { ArrowRight } from '@lucide/vue'
import { computed } from 'vue'
import type { Game, GameUpdate, Proposal } from '@/api/types'
import GameArt from '@/components/game/GameArt.vue'
import { starsLabel } from '@/components/ui/StarRating.vue'
import { useLibrary } from '@/composables/useLibrary'
import { formatHours } from '@/lib/format'
import { statusLabel } from '@/lib/status'

const props = defineProps<{
  payload: Extract<Proposal, { kind: 'update_game' }>['payload']
  pending: boolean
}>()

const { games } = useLibrary()

const FIELDS: { key: keyof GameUpdate; label: string; format: (values: GameUpdate) => string }[] = [
  { key: 'status', label: 'Status', format: ({ status }) => (status ? statusLabel(status) : '') },
  { key: 'platform', label: 'Plataforma', format: ({ platform }) => platform ?? '' },
  {
    key: 'hours_played',
    label: 'Horas',
    format: ({ hours_played }) => formatHours(hours_played ?? 0),
  },
  { key: 'rating', label: 'Nota', format: ({ rating }) => (rating ? starsLabel(rating) : 'Sem nota') },
  { key: 'notes', label: 'Anotações', format: ({ notes }) => notes || 'Sem anotações' },
]

const changes = computed(() => {
  // Depois de confirmada, o jogo já tem o valor novo: não há mais "antes" para mostrar.
  const current: Game | undefined = props.pending
    ? games.value.find((game) => game.id === props.payload.game_id)
    : undefined
  return FIELDS.filter(({ key }) => props.payload.changes[key] !== undefined).map(
    ({ key, label, format }) => ({
      key,
      label,
      before: current && format(current),
      after: format(props.payload.changes),
    }),
  )
})
</script>

<template>
  <div class="game">
    <div class="cover">
      <GameArt :title="payload.title" :cover-url="payload.cover_url" variant="poster" />
    </div>
    <div class="info">
      <p class="title">{{ payload.title }}</p>
      <dl>
        <div v-for="change in changes" :key="change.key">
          <dt>{{ change.label }}</dt>
          <dd>
            <template v-if="change.before !== undefined">
              <span class="before"><span class="sr-only">de </span>{{ change.before }}</span>
              <ArrowRight aria-hidden="true" /><span class="sr-only"> para </span>
            </template>
            <strong>{{ change.after }}</strong>
          </dd>
        </div>
      </dl>
    </div>
  </div>
</template>

<style scoped>
.game {
  display: flex;
  gap: 16px;
}

.cover {
  flex: none;
  align-self: start;
  width: 72px;
  overflow: hidden;
  aspect-ratio: 3 / 4;
  border-radius: 4px;
}

.info {
  flex: 1;
  min-width: 0;
}

.title {
  font-size: 1.125rem;
  font-weight: 700;
  line-height: 1.25;
}

dl {
  display: grid;
  gap: 6px;
  margin-top: 10px;
}

dl > div {
  display: grid;
  grid-template-columns: 88px 1fr;
  gap: 8px;
}

dt,
.before {
  color: var(--text-muted);
}

dd {
  margin: 0;
  overflow-wrap: anywhere;
}

dd svg {
  display: inline-block;
  width: 15px;
  height: 15px;
  margin-inline: 8px;
  color: var(--text-muted);
  vertical-align: -2px;
}
</style>
