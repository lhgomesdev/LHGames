<script setup lang="ts">
import { LoaderCircle, PencilLine, Search } from '@lucide/vue'
import { computed, nextTick, onMounted, ref, useTemplateRef, watch } from 'vue'
import type { CatalogGame } from '@/api/types'
import GameArt from '@/components/game/GameArt.vue'
import { useCatalogSearch } from '@/composables/useCatalogSearch'
import { useLibrary } from '@/composables/useLibrary'
import { useServer } from '@/composables/useServer'

const query = defineModel<string>({ required: true })
const emit = defineEmits<{ pick: [game: CatalogGame]; manual: [] }>()

const { results, state, error, search } = useCatalogSearch(query)
const { games } = useLibrary()
const { health } = useServer()

const input = useTemplateRef('input')
const list = useTemplateRef('list')
const active = ref(0)

const term = computed(() => query.value.trim())
/** A última opção é sempre o cadastro manual. */
const optionCount = computed(() => (term.value ? results.value.length + 1 : 0))
const ownedIds = computed(() => new Set(games.value.map((game) => game.igdb_id)))

const statusText = computed(() => {
  if (state.value === 'loading') return 'Buscando…'
  if (state.value === 'error') return `A busca falhou. ${error.value}`
  if (state.value !== 'ready') return ''
  if (results.value.length === 0) return 'Nenhum jogo com esse nome no catálogo.'
  return results.value.length === 1 ? '1 resultado' : `${results.value.length} resultados`
})

function choose(index: number) {
  const game = results.value[index]
  if (game) emit('pick', game)
  else if (term.value) emit('manual')
}

async function move(step: 1 | -1) {
  if (!optionCount.value) return
  active.value = (active.value + step + optionCount.value) % optionCount.value
  await nextTick()
  list.value?.querySelector('[aria-selected="true"]')?.scrollIntoView({ block: 'nearest' })
}

function onEnter() {
  // Durante a busca a lista ainda é a do termo anterior.
  if (state.value !== 'loading') choose(active.value)
}

const details = (game: CatalogGame) =>
  [game.release_year, game.platforms.slice(0, 3).join(', ')].filter(Boolean).join(' · ')

watch(results, () => (active.value = 0))
onMounted(() => {
  input.value?.focus()
  if (term.value) search()
})
</script>

<template>
  <div class="search">
    <Search aria-hidden="true" />
    <input
      ref="input"
      v-model="query"
      autofocus
      class="field"
      role="combobox"
      aria-label="Nome do jogo"
      aria-autocomplete="list"
      aria-controls="catalog-options"
      :aria-expanded="optionCount > 0"
      :aria-activedescendant="optionCount ? `catalog-option-${active}` : undefined"
      placeholder="Nome do jogo"
      maxlength="100"
      autocomplete="off"
      spellcheck="false"
      @keydown.down.prevent="move(1)"
      @keydown.up.prevent="move(-1)"
      @keydown.enter.prevent="onEnter"
    />
    <LoaderCircle v-if="state === 'loading'" class="busy spin" aria-hidden="true" />
  </div>

  <p class="status muted" role="status">
    {{ statusText }}
    <button v-if="state === 'error'" type="button" @click="search">Tentar de novo</button>
  </p>

  <ul
    v-show="optionCount"
    id="catalog-options"
    ref="list"
    role="listbox"
    aria-label="Jogos encontrados"
    :class="{ stale: state === 'loading' }"
  >
    <li
      v-for="(game, index) in results"
      :id="`catalog-option-${index}`"
      :key="game.igdb_id"
      role="option"
      :aria-selected="active === index"
      @pointermove="active = index"
      @click="choose(index)"
    >
      <div class="cover">
        <GameArt :title="game.title" :cover-url="game.cover_url" variant="poster" />
      </div>
      <div>
        <p class="title">{{ game.title }}</p>
        <p class="muted">{{ details(game) }}</p>
      </div>
      <span v-if="ownedIds.has(game.igdb_id)" class="owned">Na biblioteca</span>
    </li>
    <li
      :id="`catalog-option-${results.length}`"
      role="option"
      class="manual"
      :aria-selected="active === results.length"
      @pointermove="active = results.length"
      @click="choose(results.length)"
    >
      <PencilLine aria-hidden="true" />
      <p>Cadastrar “{{ term }}” à mão</p>
    </li>
  </ul>

  <p v-if="!optionCount" class="hint muted">
    Comece a digitar para trazer capa, gêneros e duração.
    <template v-if="health?.catalog === 'sample'">
      Por enquanto a busca usa um catálogo de exemplo, com poucos jogos.
    </template>
  </p>
</template>

<style scoped>
.search {
  position: relative;
}

.search svg {
  position: absolute;
  top: 15px;
  left: 14px;
  width: 20px;
  height: 20px;
  color: var(--text-muted);
}

.search .busy {
  right: 14px;
  left: auto;
}

.field {
  min-height: 50px;
  padding-inline: 44px;
  font-size: 1.0625rem;
}

.status {
  min-height: 24px;
  margin-top: 10px;
  font-size: 0.9375rem;
}

.status button {
  color: var(--text);
  text-decoration: underline;
  text-underline-offset: 3px;
}

ul {
  margin-top: 6px;
  margin-inline: -12px;
}

.stale {
  opacity: 0.55;
}

li {
  display: flex;
  align-items: center;
  gap: 16px;
  min-height: 56px;
  padding: 8px 12px;
  border-radius: var(--radius);
  cursor: pointer;
}

li[aria-selected='true'] {
  background: var(--surface-raised);
  box-shadow: inset 3px 0 var(--accent);
}

.cover {
  flex: none;
  width: 48px;
  overflow: hidden;
  aspect-ratio: 3 / 4;
  border-radius: 3px;
}

.title {
  font-weight: 650;
  line-height: 1.3;
}

li .muted {
  font-size: 0.875rem;
}

.owned {
  margin-left: auto;
  color: var(--text-muted);
  font-size: 0.875rem;
  white-space: nowrap;
}

.manual svg {
  width: 20px;
  margin-inline: 14px;
  color: var(--text-muted);
}

.manual p {
  overflow-wrap: anywhere;
}

.hint {
  max-width: 48ch;
}
</style>
