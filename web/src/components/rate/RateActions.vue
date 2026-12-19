<script setup lang="ts">
import { Heart, SkipForward, ThumbsDown, ThumbsUp, Undo2 } from '@lucide/vue'
import { SKIP, SWIPES, type Verdict } from './verdicts'

defineProps<{ undoLabel: string | null }>()
const emit = defineEmits<{ decide: [verdict: Verdict]; undo: [] }>()

const DECISIONS = [
  { verdict: SWIPES.left, icon: ThumbsDown, key: 'ArrowLeft', hint: '←' },
  { verdict: SWIPES.up, icon: Heart, key: 'ArrowUp', hint: '↑' },
  { verdict: SWIPES.right, icon: ThumbsUp, key: 'ArrowRight', hint: '→' },
  { verdict: SKIP, icon: SkipForward, key: 'P', hint: 'P' },
]
</script>

<template>
  <div class="actions" role="group" aria-label="Avaliar este jogo">
    <!-- aria-disabled em vez de disabled: ao desfazer a última ação, o botão não perde o foco. -->
    <button
      type="button"
      :aria-disabled="!undoLabel"
      :aria-label="undoLabel ?? 'Desfazer'"
      :title="undoLabel ?? undefined"
      aria-keyshortcuts="Z"
      @click="emit('undo')"
    >
      <Undo2 aria-hidden="true" />
      <span>Desfazer <kbd aria-hidden="true">Z</kbd></span>
    </button>
    <button
      v-for="{ verdict, icon, key, hint } in DECISIONS"
      :key="key"
      type="button"
      :class="verdict.tone"
      :aria-keyshortcuts="key"
      @click="emit('decide', verdict)"
    >
      <component :is="icon" aria-hidden="true" />
      <span>{{ verdict.label }} <kbd aria-hidden="true">{{ hint }}</kbd></span>
    </button>
  </div>
</template>

<style scoped>
.actions {
  display: grid;
  grid-template-columns: 1fr 1.15fr 1.15fr 1.15fr 1fr;
  gap: 6px;
}

button {
  --tone: var(--text-muted);

  display: grid;
  align-content: center;
  place-items: center;
  gap: 4px;
  min-height: 58px;
  border-radius: 10px;
  color: var(--text-muted);
  font-size: 0.8125rem;
  font-weight: 650;
  line-height: 1.1;
  white-space: nowrap;
  transition:
    background-color 0.15s,
    scale 0.15s;
}

button svg {
  width: 24px;
  height: 24px;
  color: var(--tone);
}

button[aria-disabled='true'] {
  cursor: default;
  opacity: 0.45;
}

.dislike,
.love,
.like {
  background: var(--surface-raised);
  color: var(--text);
}

.dislike {
  --tone: var(--danger);
}

.love {
  --tone: var(--warning);
}

.like {
  --tone: var(--accent);
}

button:hover:not([aria-disabled='true']) {
  background: #2c3037;
}

button:active:not([aria-disabled='true']) {
  scale: 0.94;
}

kbd {
  display: none;
  color: var(--text-muted);
  font: inherit;
  font-weight: 500;
}

@media (hover: hover) and (min-width: 768px) {
  kbd {
    display: inline;
  }
}
</style>
