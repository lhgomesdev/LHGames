<script setup lang="ts">
import { SquarePen } from '@lucide/vue'
import {
  computed,
  nextTick,
  onBeforeUnmount,
  onMounted,
  ref,
  shallowRef,
  useTemplateRef,
  watch,
} from 'vue'
import RateActions from '@/components/rate/RateActions.vue'
import RateNote from '@/components/rate/RateNote.vue'
import RateStatus from '@/components/rate/RateStatus.vue'
import RateSummary from '@/components/rate/RateSummary.vue'
import SwipeStack from '@/components/rate/SwipeStack.vue'
import { SKIP, starsVerdict, SWIPES, type Verdict } from '@/components/rate/verdicts'
import StarRating, { starsLabel } from '@/components/ui/StarRating.vue'
import StateMessage from '@/components/ui/StateMessage.vue'
import { useLibrary } from '@/composables/useLibrary'
import { useRateDeck, type RateAction } from '@/composables/useRateDeck'
import { formatHours } from '@/lib/format'

const { state, error, ensureLoaded, refresh } = useLibrary()
const deck = useRateDeck()
const { cards, current, note, history, done, total } = deck

const stage = useTemplateRef('stage')
const noteButton = useTemplateRef('noteButton')
const verdict = shallowRef<Verdict | null>(null)
const exit = ref<Verdict['exit']>('right')
const isReturning = ref(false)
const isNoteOpen = ref(false)
const announcement = ref('')

const undoLabel = computed(() => {
  const last = history.value.at(-1)
  return last ? `Desfazer ${describe(last)}` : null
})

function describe(action: RateAction): string {
  if (action.kind === 'rating') return `${starsLabel(action.rating)} em ${action.title}`
  if (action.kind === 'skip') return `o pulo de ${action.title}`
  return `${action.kind === 'status' ? 'o status' : 'a anotação'} de ${action.title}`
}

function announce(event: string) {
  const game = current.value
  const next = game && `Agora: ${game.title}, ${formatHours(game.hours_played)} jogadas.`
  announcement.value = [event, next].filter(Boolean).join(' ')
}

async function decide(choice: Verdict) {
  const game = current.value
  if (!game || verdict.value) return
  verdict.value = choice
  exit.value = choice.exit
  isReturning.value = false
  isNoteOpen.value = false
  // O cartão precisa ser desenhado com o carimbo antes de sair da pilha.
  await nextTick()
  if (choice.rating === null) {
    deck.skip()
    announce(`${game.title} pulado.`)
  } else {
    deck.rate(choice.rating)
    announce(`${starsLabel(choice.rating)} para ${game.title}.`)
  }
  verdict.value = null
}

function undo() {
  const wasFinished = !current.value
  const action = deck.undo()
  if (!action) return
  if (action.kind === 'rating') exit.value = starsVerdict(action.rating).exit
  if (action.kind === 'skip') exit.value = SKIP.exit
  isReturning.value = true
  announce(`Desfeito: ${describe(action)}.`)
  if (wasFinished) void focusStage()
}

function reviewSkipped() {
  deck.reviewSkipped()
  announce('De volta aos pulados.')
  void focusStage()
}

async function focusStage() {
  await nextTick()
  stage.value?.focus()
}

async function closeNote() {
  deck.saveNote()
  isNoteOpen.value = false
  await nextTick()
  noteButton.value?.focus()
}

const SHORTCUTS: Record<string, () => unknown> = {
  arrowleft: () => decide(SWIPES.left),
  arrowup: () => decide(SWIPES.up),
  arrowright: () => decide(SWIPES.right),
  1: () => decide(starsVerdict(2)),
  2: () => decide(starsVerdict(4)),
  3: () => decide(starsVerdict(6)),
  4: () => decide(starsVerdict(8)),
  5: () => decide(starsVerdict(10)),
  p: () => decide(SKIP),
  z: undo,
}

function onKeydown(event: KeyboardEvent) {
  const isTyping =
    event.target instanceof Element &&
    event.target.closest('input, textarea, select, [contenteditable]')
  const hasModifier = event.ctrlKey || event.metaKey || event.altKey
  if (event.defaultPrevented || event.repeat || isTyping || hasModifier) return
  if (document.querySelector('dialog[open]')) return
  const run = SHORTCUTS[event.key.toLowerCase()]
  if (!run || (!current.value && !history.value.length)) return
  event.preventDefault()
  run()
}

function saveNoteWhenHidden() {
  if (document.hidden) deck.saveNote()
}

onMounted(() => {
  window.addEventListener('keydown', onKeydown)
  document.addEventListener('visibilitychange', saveNoteWhenHidden)
})
onBeforeUnmount(() => {
  window.removeEventListener('keydown', onKeydown)
  document.removeEventListener('visibilitychange', saveNoteWhenHidden)
  deck.saveNote()
})

watch(
  state,
  (value) => {
    if (value === 'ready') deck.startSession()
  },
  { immediate: true },
)
void ensureLoaded()
</script>

<template>
  <p class="sr-only" role="status">{{ announcement }}</p>

  <div v-if="state === 'ready' && current" class="rate">
    <header>
      <h1>Avaliar</h1>
      <p class="muted">{{ done + 1 }} de {{ total }}</p>
      <div class="progress" aria-hidden="true">
        <div :style="{ transform: `scaleX(${done / total})` }" />
      </div>
    </header>

    <section ref="stage" class="stage" tabindex="-1" aria-label="Jogo para avaliar">
      <SwipeStack
        :games="cards"
        :verdict="verdict"
        :exit="exit"
        :returning="isReturning"
        @swipe="decide(SWIPES[$event])"
      >
        <RateNote v-if="isNoteOpen" v-model="note" :title="current.title" @close="closeNote" />
      </SwipeStack>
    </section>

    <div class="opinion">
      <StarRating
        :model-value="current.rating"
        label="Nota em estrelas"
        @update:model-value="decide(starsVerdict($event))"
      />
      <button
        ref="noteButton"
        type="button"
        class="comment"
        :class="{ filled: note }"
        :aria-expanded="isNoteOpen"
        @click="isNoteOpen ? closeNote() : (isNoteOpen = true)"
      >
        <SquarePen aria-hidden="true" /> Comentar
        <span v-if="note" class="sr-only">(já tem anotação)</span>
      </button>
    </div>
    <RateStatus :model-value="current.status" @update:model-value="deck.setStatus" />
    <RateActions :undo-label="undoLabel" @decide="decide" @undo="undo" />
    <p class="hint muted">Arraste o cartão ou use o teclado: 1 a 5 dão estrelas.</p>
  </div>

  <div v-else-if="state === 'loading'" class="rate" aria-busy="true">
    <p class="sr-only" role="status">Carregando os jogos</p>
    <div class="skeleton card-skeleton" />
    <div class="skeleton controls-skeleton" />
  </div>

  <div v-else class="page">
    <StateMessage
      v-if="state === 'error'"
      title="Os jogos não carregaram"
      :message="error"
      :retry="refresh"
    />
    <RateSummary v-else-if="history.length" @undo="undo" @review="reviewSkipped" />
    <StateMessage
      v-else
      title="Nenhum jogo esperando nota"
      message="Aqui aparecem os jogos que você já jogou e ainda não avaliou."
    >
      <RouterLink to="/biblioteca" class="btn">Ver a biblioteca</RouterLink>
    </StateMessage>
  </div>
</template>

<style scoped>
/* A tela inteira cabe sem rolar, para o gesto de subir não disputar com a rolagem. */
.rate {
  display: flex;
  flex-direction: column;
  gap: 8px;
  height: calc(100dvh - var(--bottom-nav-height));
  min-height: 520px;
  padding: calc(var(--nav-height) + 4px) max(16px, 50% - 224px) 8px;
  /* O cartão sai pelos lados; sem o corte, a página do celular alargaria junto. */
  overflow: clip;
}

header {
  display: grid;
  grid-template-columns: 1fr auto;
  align-items: baseline;
  gap: 6px;
}

h1 {
  font-size: 1.25rem;
  font-weight: 800;
  letter-spacing: -0.01em;
}

header p {
  font-size: 0.9375rem;
  font-variant-numeric: tabular-nums;
}

.progress {
  grid-column: 1 / -1;
  height: 3px;
  overflow: hidden;
  border-radius: 2px;
  background: var(--surface-raised);
}

.progress div {
  height: 100%;
  background: var(--accent);
  transform-origin: left;
  transition: transform 0.4s var(--ease-out);
}

.stage {
  display: grid;
  flex: 1;
  min-height: 0;
  margin-top: 4px;
}

.stage:focus {
  outline: none;
}

.opinion {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 8px;
}

.comment {
  display: flex;
  flex: none;
  align-items: center;
  gap: 6px;
  min-height: 44px;
  padding-inline: 8px;
  border-radius: var(--radius);
  color: var(--text-muted);
  font-size: 0.9375rem;
  font-weight: 600;
}

.comment:hover {
  color: var(--text);
}

.comment svg {
  width: 18px;
  height: 18px;
}

.filled svg {
  color: var(--accent);
}

.hint {
  display: none;
  font-size: 0.875rem;
  text-align: center;
}

.card-skeleton {
  flex: 1;
  width: min(100%, 360px);
  margin-inline: auto;
  border-radius: 12px;
}

.controls-skeleton {
  height: 160px;
}

@media (hover: hover) and (min-width: 768px) {
  .hint {
    display: block;
  }
}
</style>
