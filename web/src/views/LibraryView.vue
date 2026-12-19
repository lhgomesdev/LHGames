<script setup lang="ts">
import { Download, Plus, Search, Star } from '@lucide/vue'
import { computed, ref } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import type { Game, GameStatus } from '@/api/types'
import GameCard from '@/components/game/GameCard.vue'
import StateMessage from '@/components/ui/StateMessage.vue'
import { useAddGame } from '@/composables/useAddGame'
import { useLibrary } from '@/composables/useLibrary'
import { useRateDeck } from '@/composables/useRateDeck'
import { useSteamImport } from '@/composables/useSteamImport'
import { formatHours, formatNumber, normalize } from '@/lib/format'
import { hoursToBeat, isGameStatus, STATUSES } from '@/lib/status'

const byTitle = (a: Game, b: Game) => a.title.localeCompare(b.title, 'pt-BR')

const SORTS = {
  recent: {
    label: 'Mexidos por último',
    compare: (a: Game, b: Game) => b.updated_at.localeCompare(a.updated_at),
  },
  title: { label: 'Título', compare: byTitle },
  rating: {
    label: 'Maior nota',
    compare: (a: Game, b: Game) => (b.rating ?? 0) - (a.rating ?? 0) || byTitle(a, b),
  },
  played: {
    label: 'Mais jogados',
    compare: (a: Game, b: Game) => b.hours_played - a.hours_played || byTitle(a, b),
  },
  short: {
    label: 'Mais curtos',
    compare: (a: Game, b: Game) =>
      (hoursToBeat(a) ?? Infinity) - (hoursToBeat(b) ?? Infinity) || byTitle(a, b),
  },
}

const route = useRoute()
const router = useRouter()
const { games, state, error, ensureLoaded, refresh } = useLibrary()
const { openAddGame } = useAddGame()
const { isAvailable, openSteamImport } = useSteamImport()
const { unrated } = useRateDeck()

const search = ref('')
const sort = ref<keyof typeof SORTS>('recent')
const status = computed(() => (isGameStatus(route.query.status) ? route.query.status : null))

const filters = computed(() => [
  { value: null, label: 'Todos', count: games.value.length },
  ...STATUSES.map(({ value, label }) => ({
    value,
    label,
    count: games.value.filter((game) => game.status === value).length,
  })),
])

const visible = computed(() => {
  const term = normalize(search.value)
  return games.value
    .filter((game) => !status.value || game.status === status.value)
    .filter((game) => normalize(game.title).includes(term))
    .sort(SORTS[sort.value].compare)
})

const stats = computed(() => {
  const played = games.value.reduce((total, game) => total + game.hours_played, 0)
  const backlog = games.value
    .filter((game) => game.status === 'backlog')
    .reduce((total, game) => total + (game.hours_to_beat ?? 0), 0)
  const ratings = games.value.flatMap((game) => game.rating ?? [])
  const average = ratings.reduce((total, rating) => total + rating, 0) / ratings.length
  return [
    `${games.value.length} ${games.value.length === 1 ? 'jogo' : 'jogos'}`,
    `${formatHours(played)} jogadas`,
    backlog > 0 && `${formatHours(backlog)} de backlog`,
    ratings.length > 0 && `média de ${formatNumber(Math.round(average * 5) / 10)} estrelas`,
  ]
    .filter(Boolean)
    .join(' · ')
})

function filterBy(value: GameStatus | null) {
  void router.replace({ query: value ? { status: value } : {} })
}

function clearFilters() {
  search.value = ''
  filterBy(null)
}

void ensureLoaded()
</script>

<template>
  <div class="page">
    <h1 class="page-title">Biblioteca</h1>

    <div v-if="state === 'loading'" class="grid loading" aria-busy="true">
      <p class="sr-only" role="status">Carregando a biblioteca</p>
      <div v-for="index in 14" :key="index" class="skeleton" />
    </div>

    <StateMessage
      v-else-if="state === 'error'"
      title="A biblioteca não carregou"
      :message="error"
      :retry="refresh"
    />

    <StateMessage
      v-else-if="games.length === 0"
      title="Nenhum jogo por aqui ainda"
      message="Busque pelo nome para trazer capa e detalhes, ou cadastre à mão."
    >
      <button type="button" class="btn btn--primary" @click="openAddGame">
        <Plus aria-hidden="true" /> Adicionar um jogo
      </button>
      <button v-if="isAvailable" type="button" class="btn" @click="openSteamImport">
        <Download aria-hidden="true" /> Importar da Steam
      </button>
      <RouterLink to="/chat" class="btn">Contar no chat</RouterLink>
    </StateMessage>

    <template v-else>
      <p class="stats muted">{{ stats }}</p>

      <div class="toolbar">
        <div class="search">
          <Search aria-hidden="true" />
          <input
            v-model="search"
            type="search"
            class="field"
            placeholder="Buscar na biblioteca"
            aria-label="Buscar na biblioteca"
          />
        </div>
        <select v-model="sort" class="field sort" aria-label="Ordenar por">
          <option v-for="({ label }, key) in SORTS" :key="key" :value="key">{{ label }}</option>
        </select>
        <div class="shortcuts">
          <RouterLink v-if="unrated.length" to="/avaliar" class="btn">
            <Star aria-hidden="true" /> Avaliar jogos
          </RouterLink>
          <button v-if="isAvailable" type="button" class="btn" @click="openSteamImport">
            <Download aria-hidden="true" /> Importar da Steam
          </button>
        </div>
      </div>

      <div class="filters" role="group" aria-label="Filtrar por status">
        <button
          v-for="filter in filters"
          :key="filter.label"
          type="button"
          class="chip"
          :aria-pressed="status === filter.value"
          @click="filterBy(filter.value)"
        >
          {{ filter.label }} <span class="count">{{ filter.count }}</span>
        </button>
      </div>

      <ul v-if="visible.length" class="grid">
        <li v-for="game in visible" :key="game.id">
          <GameCard :game="game" variant="poster" />
        </li>
      </ul>
      <StateMessage
        v-else
        title="Nada com esses filtros"
        message="Tente outro nome ou veja todos os status."
      >
        <button type="button" class="btn" @click="clearFilters">Limpar filtros</button>
      </StateMessage>
    </template>
  </div>
</template>

<style scoped>
.stats {
  margin-top: 8px;
}

.toolbar {
  display: flex;
  gap: 10px;
  margin-top: 28px;
}

.search {
  position: relative;
  flex: 1;
  max-width: 420px;
}

.search svg {
  position: absolute;
  top: 13px;
  left: 13px;
  width: 18px;
  color: var(--text-muted);
  pointer-events: none;
}

.search .field {
  padding-left: 40px;
}

.sort {
  width: auto;
}

.shortcuts {
  display: flex;
  flex-wrap: wrap;
  gap: 10px;
  margin-left: auto;
}

.filters {
  display: flex;
  gap: 8px;
  margin: 16px calc(var(--gutter) * -1) 0;
  padding: 4px var(--gutter);
  overflow-x: auto;
  scrollbar-width: none;
}

.filters .chip {
  flex: none;
}

.count {
  font-variant-numeric: tabular-nums;
  opacity: 0.75;
}

.grid {
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(clamp(104px, 12.6vw, 190px), 1fr));
  gap: clamp(10px, 1.2vw, 18px);
  margin-top: 24px;
}

.loading .skeleton {
  aspect-ratio: 3 / 4;
}

@media (max-width: 767px) {
  .toolbar {
    flex-direction: column;
  }

  .search {
    max-width: none;
  }

  .sort {
    width: 100%;
  }

  .shortcuts {
    margin-left: 0;
  }

  .shortcuts .btn {
    flex: 1 0 auto;
  }
}
</style>
