<script setup lang="ts">
import { computed } from 'vue'
import { createPoster } from '@/lib/posterArt'

const props = defineProps<{ title: string; variant: 'poster' | 'wide' }>()

const WIDE = { width: 1600, height: 900 }
// Proporção em que as malhas de azulejos e pontos fecham sem cortar a última linha.
const POSTER_ART = { width: 300, height: 225 }

const poster = computed(() => createPoster(props.title))
const size = computed(() => (props.variant === 'wide' ? WIDE : POSTER_ART))
const shapes = computed(() => {
  const { palette, draw } = poster.value
  return draw(size.value.width, size.value.height).map((shape) => ({
    d: shape.d,
    fill: shape.fill ? palette[shape.fill] : 'none',
    stroke: shape.stroke && palette[shape.stroke],
    'stroke-width': shape.strokeWidth,
  }))
})
</script>

<template>
  <div
    class="art"
    :class="[variant, { 'title-top': poster.titleOnTop }]"
    :style="{ background: poster.palette.bg, color: poster.palette.ink }"
    aria-hidden="true"
  >
    <svg :viewBox="`0 0 ${size.width} ${size.height}`" preserveAspectRatio="xMidYMid slice">
      <path v-for="(shape, index) in shapes" :key="index" v-bind="shape" />
    </svg>
    <div
      v-if="variant === 'poster'"
      class="title"
      :style="{
        fontSize: `${poster.titleSize}cqw`,
        fontStretch: poster.typeface.stretch,
        fontWeight: poster.typeface.weight,
        textTransform: poster.typeface.uppercase ? 'uppercase' : 'none',
      }"
    >
      {{ title }}
    </div>
  </div>
</template>

<style scoped>
.art {
  width: 100%;
  height: 100%;
  overflow: hidden;
}

.wide svg {
  width: 100%;
  height: 100%;
}

.poster {
  display: flex;
  flex-direction: column;
  container-type: size;
}

.poster svg {
  width: 100%;
  height: 56.25%;
}

.title {
  display: flex;
  flex: 1;
  align-items: flex-end;
  padding: 0 8cqw 8cqw;
  line-height: 0.96;
  word-spacing: 0.06em;
}

.title-top {
  flex-direction: column-reverse;
}

.title-top .title {
  align-items: flex-start;
  padding: 8cqw 8cqw 0;
}
</style>
