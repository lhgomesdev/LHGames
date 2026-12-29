<script setup lang="ts">
import { computed, ref, watch } from 'vue'
import { CHAR_WIDTH, pickAccent, toAscii } from '@/lib/ascii'
import { rasterizeImage, rasterizeTitle, rowsFor } from '@/lib/raster'

const props = withDefaults(
  defineProps<{
    title: string
    src?: string | null
    columns?: number
    width?: number
    height?: number
  }>(),
  { src: null, columns: 150, width: 1600, height: 900 },
)
const emit = defineEmits<{ accent: [color: string] }>()

const pixels = ref<Uint8ClampedArray | null>(null)

watch(
  () => [props.title, props.src, props.columns, props.width, props.height] as const,
  async ([title, src, columns, width, height], _, onCleanup) => {
    let stale = false
    onCleanup(() => (stale = true))
    const size = { width, height }
    const image = src && (await rasterizeImage(src, size, columns).catch(() => null))
    if (stale) return
    pixels.value = image || rasterizeTitle(title, size, columns)
    emit('accent', pickAccent(pixels.value))
  },
  { immediate: true },
)

const text = computed(() => pixels.value && toAscii(pixels.value, props.columns))
// Preenche a área como `object-fit: cover`: vale a medida que exigir a letra maior.
const fontSize = computed(
  () =>
    `max(${100 / (props.columns * CHAR_WIDTH)}cqw, ${100 / rowsFor(props, props.columns)}cqh)`,
)
</script>

<template>
  <div class="ascii" aria-hidden="true">
    <pre v-if="text" :style="{ fontSize }">{{ text }}</pre>
  </div>
</template>

<style scoped>
.ascii {
  display: grid;
  place-content: center;
  width: 100%;
  height: 100%;
  overflow: hidden;
  container-type: size;
  pointer-events: none;
  user-select: none;
}

pre {
  font-family: var(--font);
  font-weight: 500;
  line-height: 1;
}
</style>
