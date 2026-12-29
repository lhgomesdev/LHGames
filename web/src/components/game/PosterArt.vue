<script setup lang="ts">
import { computed, ref } from 'vue'
import { createPoster } from '@/lib/posterArt'
import AsciiArt from './AsciiArt.vue'

const props = defineProps<{ title: string; variant: 'poster' | 'wide' }>()

const WIDE = { width: 1600, height: 900, columns: 64 }
// Proporção em que as malhas de azulejos e pontos fecham sem cortar a última linha.
const POSTER = { width: 300, height: 225, columns: 34 }

const poster = computed(() => createPoster(props.title))
const color = ref('')
</script>

<template>
  <div
    class="art"
    :class="[variant, { 'title-top': poster.titleOnTop }]"
    :style="{ color }"
    aria-hidden="true"
  >
    <div class="drawing">
      <AsciiArt
        :title="title"
        v-bind="variant === 'wide' ? WIDE : POSTER"
        @accent="color = $event"
      />
    </div>
    <div v-if="variant === 'poster'" class="title" :style="{ fontSize: `${poster.titleSize}cqw` }">
      {{ title }}
    </div>
  </div>
</template>

<style scoped>
.art {
  width: 100%;
  height: 100%;
  overflow: hidden;
  background: var(--surface);
}

.wide .drawing {
  height: 100%;
}

.poster {
  display: flex;
  flex-direction: column;
  container-type: size;
}

.poster .drawing {
  height: 56.25%;
}

.title {
  display: flex;
  flex: 1;
  align-items: flex-end;
  padding: 0 8cqw 8cqw;
  font-weight: 800;
  line-height: 1.05;
}

.title-top {
  flex-direction: column-reverse;
}

.title-top .title {
  align-items: flex-start;
  padding: 8cqw 8cqw 0;
}
</style>
