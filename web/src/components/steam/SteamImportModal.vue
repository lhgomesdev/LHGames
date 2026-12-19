<script setup lang="ts">
import { LoaderCircle, Search } from '@lucide/vue'
import { computed, ref, shallowRef } from 'vue'
import { api } from '@/api'
import { errorMessage } from '@/api/client'
import type { GameStatus, SteamGame, SteamImportResult } from '@/api/types'
import BaseDialog from '@/components/ui/BaseDialog.vue'
import StateMessage from '@/components/ui/StateMessage.vue'
import { useLibrary } from '@/composables/useLibrary'
import { useSteamImport } from '@/composables/useSteamImport'
import { useSteamSync } from '@/composables/useSteamSync'
import { useToasts } from '@/composables/useToasts'
import { normalize } from '@/lib/format'
import SteamGameRow from './SteamGameRow.vue'

const { closeSteamImport } = useSteamImport()
const { refresh } = useLibrary()
const { notify } = useToasts()
const { lastSyncedAt } = useSteamSync()

const games = shallowRef<SteamGame[]>([])
const state = ref<'loading' | 'ready' | 'error'>('loading')
const loadError = ref('')
const selected = ref(new Set<number>())
const statuses = ref(new Map<number, GameStatus>())
const search = ref('')
const importing = ref(false)
const importError = ref('')

const visible = computed(() => {
  const term = normalize(search.value)
  return games.value.filter((game) => normalize(game.title).includes(term))
})
const sections = computed(() =>
  [
    {
      title: 'Jogos novos',
      hint: 'O status é um palpite pelas suas horas. Ajuste o que quiser antes de importar.',
      games: visible.value.filter((game) => !game.library_game),
    },
    {
      title: 'Atualizar horas',
      hint: 'Já estão na biblioteca. Status, nota e anotações não mudam.',
      games: visible.value.filter((game) => game.library_game),
    },
  ].filter((section) => section.games.length > 0),
)
const syncedLabel = computed(
  () =>
    lastSyncedAt.value &&
    new Date(lastSyncedAt.value).toLocaleString('pt-BR', { dateStyle: 'short', timeStyle: 'short' }),
)
const catalogMissing = computed(() => games.value.every((game) => game.igdb_id === null))
const countLabel = computed(() => {
  const count = selected.value.size
  if (count === 0) return 'Nenhum jogo selecionado'
  return count === 1 ? '1 jogo selecionado' : `${count} jogos selecionados`
})

function isSuggested({ library_game, igdb_id, hours_played }: SteamGame): boolean {
  return library_game ? hours_played > library_game.hours_played : igdb_id !== null
}

async function load() {
  state.value = 'loading'
  try {
    const found = await api.steam.games()
    games.value = found
    selected.value = new Set(found.filter(isSuggested).map((game) => game.steam_app_id))
    statuses.value = new Map(
      found.map((game) => [game.steam_app_id, game.library_game?.status ?? game.suggested_status]),
    )
    state.value = 'ready'
  } catch (cause) {
    loadError.value = errorMessage(cause)
    state.value = 'error'
  }
}

function toggle(id: number, isSelected: boolean) {
  if (isSelected) selected.value.add(id)
  else selected.value.delete(id)
}

/** Com um filtro ativo, vale só para os jogos à vista. */
function toggleVisible(isSelected: boolean) {
  for (const game of visible.value) toggle(game.steam_app_id, isSelected)
}

function describe({ added, updated }: SteamImportResult): string {
  const parts = [
    added > 0 && (added === 1 ? '1 jogo entrou na biblioteca' : `${added} jogos entraram na biblioteca`),
    updated > 0 && (updated === 1 ? '1 foi atualizado' : `${updated} foram atualizados`),
  ].filter(Boolean)
  return parts.length ? `${parts.join(' e ')}.` : 'Nada mudou na biblioteca.'
}

async function importSelected() {
  importing.value = true
  importError.value = ''
  try {
    const result = await api.steam.import(
      [...selected.value].map((id) => ({ steam_app_id: id, status: statuses.value.get(id)! })),
    )
    closeSteamImport()
    notify(describe(result))
    void refresh()
  } catch (cause) {
    importError.value = errorMessage(cause)
  } finally {
    importing.value = false
  }
}

function close() {
  if (!importing.value) closeSteamImport()
}

void load()
</script>

<template>
  <BaseDialog labelledby="steam-title" width="760px" @close="close">
    <div class="body">
      <h2 id="steam-title">Importar da Steam</h2>

      <div v-if="state === 'loading'" class="loading" aria-busy="true">
        <p class="muted" role="status">
          Buscando seus jogos na Steam. A primeira vez pode levar alguns segundos.
        </p>
        <div v-for="index in 6" :key="index" class="skeleton" />
      </div>

      <StateMessage
        v-else-if="state === 'error'"
        title="Seus jogos não carregaram"
        :message="loadError"
        :retry="load"
      />

      <StateMessage
        v-else-if="games.length === 0"
        title="Nenhum jogo nessa conta"
        message="A Steam respondeu, mas não há jogos no perfil configurado."
      />

      <template v-else>
        <p v-if="syncedLabel" class="notice muted">
          Horas e conquistas sincronizam sozinhas. Última vez: {{ syncedLabel }}.
        </p>
        <p v-if="catalogMissing" class="notice muted">
          O catálogo não reconheceu nenhum jogo agora. Tente mais tarde para importar com gêneros e
          duração.
        </p>

        <div class="toolbar">
          <div class="search">
            <Search aria-hidden="true" />
            <input
              v-model="search"
              type="search"
              class="field"
              placeholder="Filtrar por nome"
              aria-label="Filtrar por nome"
            />
          </div>
          <button type="button" class="btn" @click="toggleVisible(true)">Marcar todos</button>
          <button type="button" class="btn" @click="toggleVisible(false)">Desmarcar todos</button>
        </div>

        <section v-for="section in sections" :key="section.title">
          <h3>{{ section.title }} <span class="muted">{{ section.games.length }}</span></h3>
          <p class="muted">{{ section.hint }}</p>
          <ul>
            <SteamGameRow
              v-for="game in section.games"
              :key="game.steam_app_id"
              :game="game"
              :selected="selected.has(game.steam_app_id)"
              :status="statuses.get(game.steam_app_id)!"
              @update:selected="toggle(game.steam_app_id, $event)"
              @update:status="statuses.set(game.steam_app_id, $event)"
            />
          </ul>
        </section>
        <p v-if="sections.length === 0" class="muted" role="status">Nenhum jogo com esse nome.</p>
      </template>
    </div>

    <footer v-if="state === 'ready' && games.length > 0">
      <p v-if="importError" class="form-error" role="alert">{{ importError }}</p>
      <p v-else class="muted" role="status">{{ countLabel }}</p>
      <button
        type="button"
        class="btn btn--primary"
        :disabled="importing || selected.size === 0"
        @click="importSelected"
      >
        <LoaderCircle v-if="importing" class="spin" aria-hidden="true" />
        {{ importing ? 'Importando…' : 'Importar' }}
      </button>
    </footer>
  </BaseDialog>
</template>

<style scoped>
.body {
  min-height: 420px;
  padding: 24px clamp(16px, 4vw, 32px);
}

h2 {
  margin-bottom: 20px;
  padding-right: 48px;
  font-size: 1.5rem;
  font-weight: 750;
}

.loading {
  display: grid;
  gap: 10px;
}

.loading .skeleton {
  height: 62px;
}

.notice {
  margin-bottom: 16px;
}

.toolbar {
  display: flex;
  flex-wrap: wrap;
  gap: 10px;
}

.search {
  position: relative;
  flex: 1 1 220px;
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

section {
  margin-top: 28px;
}

h3 {
  margin-bottom: 6px;
  font-size: 1.125rem;
  font-weight: 700;
}

h3 .muted {
  font-weight: 550;
  font-variant-numeric: tabular-nums;
}

section > p {
  font-size: 0.9375rem;
}

ul {
  margin-top: 8px;
  margin-inline: -12px;
}

footer {
  position: sticky;
  z-index: 1;
  /* Desconta o respiro do BaseDialog, para a lista não aparecer abaixo do rodapé. */
  bottom: calc(-1 * clamp(16px, 5vh, 56px));
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 16px;
  padding: 12px clamp(16px, 4vw, 32px) calc(12px + env(safe-area-inset-bottom));
  border-top: 1px solid var(--line);
  border-radius: 0 0 10px 10px;
  background: var(--surface);
  font-variant-numeric: tabular-nums;
}

footer .btn {
  flex: none;
}

@media (max-width: 767px) {
  /* Título fixo: sem ele, o botão de fechar passa por cima dos seletores de status. */
  h2 {
    position: sticky;
    z-index: 1;
    top: 0;
    margin: -24px calc(-1 * clamp(16px, 4vw, 32px)) 12px;
    padding: 17px 68px 13px clamp(16px, 4vw, 32px);
    background: var(--surface);
  }

  .search {
    flex-basis: 100%;
  }

  .toolbar .btn {
    flex: 1;
  }

  ul {
    margin-inline: 0;
  }

  footer {
    bottom: 0;
    border-radius: 0;
  }
}
</style>
