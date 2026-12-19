<script lang="ts">
import { formatNumber } from '@/lib/format'

/** 7 vira "3,5 estrelas". */
export const starsLabel = (rating: number) =>
  `${formatNumber(rating / 2)} ${rating <= 2 ? 'estrela' : 'estrelas'}`
</script>

<script setup lang="ts">
import { Star } from '@lucide/vue'
import { computed, ref, useTemplateRef } from 'vue'

/**
 * Nota de 1 a 10 em cinco estrelas com meias. No teclado, as setas andam entre as meias
 * estrelas e Enter escolhe; com o dedo, dá para arrastar e soltar no valor.
 * O tamanho vem de `--star-size` e a cor de `--star-color`.
 */
const props = withDefaults(
  defineProps<{ modelValue: number | null; readonly?: boolean; label?: string }>(),
  { label: 'Nota' },
)
const emit = defineEmits<{ 'update:modelValue': [rating: number] }>()

const MAX = 10
const VERTICAL_TOLERANCE_PX = 24
const CLICK_AFTER_POINTER_MS = 300
const STEPS: Record<string, number> = { ArrowRight: 1, ArrowUp: 1, ArrowLeft: -1, ArrowDown: -1 }

const root = useTemplateRef('root')
const preview = ref<number | null>(null)
let pressed = false
let pickedAt = -Infinity

const shown = computed(() => preview.value ?? props.modelValue ?? 0)
const readonlyLabel = computed(
  () => `${props.label}: ${props.modelValue ? starsLabel(props.modelValue) : 'sem nota'}`,
)

const clamp = (value: number, min: number, max: number) => Math.min(max, Math.max(min, value))

/** Quanto da estrela (1 a 5) fica sem cor, em %. */
const emptyPart = (star: number) => 100 - clamp(shown.value - 2 * (star - 1), 0, 2) * 50

function pick(rating: number) {
  preview.value = null
  emit('update:modelValue', rating)
}

function ratingAt(event: PointerEvent): number | null {
  const { left, width, top, bottom } = root.value!.getBoundingClientRect()
  const isNear =
    event.clientY > top - VERTICAL_TOLERANCE_PX && event.clientY < bottom + VERTICAL_TOLERANCE_PX
  return isNear ? clamp(Math.ceil(((event.clientX - left) / width) * MAX), 1, MAX) : null
}

function onPointerdown(event: PointerEvent) {
  if (event.button !== 0) return
  pressed = true
  preview.value = ratingAt(event)
}

function onPointermove(event: PointerEvent) {
  if (pressed || event.pointerType === 'mouse') preview.value = ratingAt(event)
}

function onPointerup(event: PointerEvent) {
  if (!pressed) return
  pressed = false
  pickedAt = event.timeStamp
  const rating = ratingAt(event)
  if (rating) pick(rating)
}

function cancelPointer() {
  pressed = false
  preview.value = null
}

const pointerHandlers = {
  // Sem isto o clique levaria o foco, e as setas do teclado passariam a mexer nas estrelas.
  mousedown: (event: MouseEvent) => event.preventDefault(),
  pointerdown: onPointerdown,
  pointermove: onPointermove,
  pointerup: onPointerup,
  pointerleave: cancelPointer,
  pointercancel: cancelPointer,
}

// Teclado e leitor de tela só geram o clique; no mouse e no toque ele repete o pointerup.
function onClick(event: MouseEvent, rating: number) {
  if (event.timeStamp - pickedAt > CLICK_AFTER_POINTER_MS) pick(rating)
}

function onKeydown(event: KeyboardEvent, rating: number) {
  const step = STEPS[event.key]
  if (!step) return
  event.preventDefault()
  const next = clamp(rating + step, 1, MAX)
  root.value?.querySelector<HTMLElement>(`[data-rating="${next}"]`)?.focus()
}
</script>

<template>
  <div
    ref="root"
    class="stars"
    :class="{ interactive: !readonly }"
    :role="readonly ? 'img' : 'group'"
    :aria-label="readonly ? readonlyLabel : label"
    v-on="readonly ? {} : pointerHandlers"
  >
    <span v-for="star in 5" :key="star" class="star" aria-hidden="true">
      <Star class="outline" />
      <Star class="fill" :style="{ clipPath: `inset(0 ${emptyPart(star)}% 0 0)` }" />
    </span>
    <div v-if="!readonly" class="halves">
      <button
        v-for="rating in MAX"
        :key="rating"
        type="button"
        :data-rating="rating"
        :tabindex="rating === (modelValue ?? 1) ? 0 : -1"
        :aria-label="starsLabel(rating)"
        :aria-pressed="modelValue === rating"
        @focus="preview = rating"
        @blur="preview = null"
        @keydown="onKeydown($event, rating)"
        @click="onClick($event, rating)"
      />
    </div>
  </div>
</template>

<style scoped>
.stars {
  position: relative;
  display: inline-grid;
  grid-template-columns: repeat(5, 1fr);
  width: calc(var(--star-size, 44px) * 5);
  max-width: 100%;
  color: var(--star-color, var(--accent));
}

.interactive {
  min-height: 44px;
  cursor: pointer;
  touch-action: none;
  user-select: none;
}

.star {
  display: grid;
  place-items: center;
}

.star svg {
  grid-area: 1 / 1;
  width: 82%;
  height: auto;
}

.outline {
  opacity: 0.55;
  stroke-width: 1.5;
}

.fill {
  fill: currentcolor;
}

.halves {
  position: absolute;
  inset: 0;
  display: grid;
  grid-template-columns: repeat(10, 1fr);
}

.halves button {
  border-radius: 4px;
  touch-action: none;
}

.halves button:focus-visible {
  outline-offset: 0;
}
</style>
