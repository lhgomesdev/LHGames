<script setup lang="ts">
import { computed } from 'vue'
import type { GameStatus, SteamGame } from '@/api/types'
import GameArt from '@/components/game/GameArt.vue'
import { formatHours } from '@/lib/format'
import { STATUSES } from '@/lib/status'

const props = defineProps<{ game: SteamGame }>()
const selected = defineModel<boolean>('selected', { required: true })
const status = defineModel<GameStatus>('status', { required: true })

const details = computed(() => {
  const { hours_played, library_game, igdb_id } = props.game
  if (library_game) {
    return hours_played > library_game.hours_played
      ? `${formatHours(library_game.hours_played)} → ${formatHours(hours_played)}`
      : `${formatHours(library_game.hours_played)} · em dia`
  }
  const played = hours_played > 0 ? `${formatHours(hours_played)} jogadas` : 'Nunca jogado'
  return igdb_id === null ? `${played} · fora do catálogo` : played
})
</script>

<template>
  <li>
    <label>
      <input v-model="selected" type="checkbox" />
      <span class="cover">
        <GameArt :title="game.title" :cover-url="game.cover_url" variant="poster" />
      </span>
      <span class="text">
        <span class="title">{{ game.title }}</span>
        <span class="muted">{{ details }}</span>
      </span>
    </label>
    <select
      v-if="!game.library_game"
      v-model="status"
      class="field"
      :aria-label="`Status de ${game.title}`"
    >
      <option v-for="{ value, label } in STATUSES" :key="value" :value="value">{{ label }}</option>
    </select>
  </li>
</template>

<style scoped>
/* Linhas fora da tela não são desenhadas: a lista pode passar de 500 jogos. */
li {
  display: flex;
  align-items: center;
  gap: 12px;
  padding: 4px 12px;
  border-radius: var(--radius);
  content-visibility: auto;
  contain-intrinsic-height: auto 72px;
}

li:hover {
  background: var(--surface-raised);
}

label {
  display: flex;
  flex: 1;
  align-items: center;
  gap: 14px;
  min-width: 0;
  min-height: 64px;
  cursor: pointer;
}

input {
  flex: none;
  width: 20px;
  height: 20px;
  margin: 0;
  accent-color: var(--accent);
}

.cover {
  flex: none;
  width: 42px;
  overflow: hidden;
  aspect-ratio: 3 / 4;
  border-radius: 3px;
}

.text {
  display: grid;
  min-width: 0;
}

.title {
  font-weight: 650;
  line-height: 1.3;
  overflow-wrap: anywhere;
}

.text .muted {
  font-size: 0.875rem;
}

select {
  flex: none;
  width: 168px;
}

@media (max-width: 767px) {
  li {
    gap: 8px;
    padding-inline: 0;
  }

  label {
    gap: 10px;
  }

  select {
    width: 118px;
    padding-inline: 8px;
  }
}
</style>
