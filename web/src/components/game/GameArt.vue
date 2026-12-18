<script setup lang="ts">
import { computed, ref, watch } from 'vue'
import PosterArt from './PosterArt.vue'

const props = defineProps<{
  title: string
  coverUrl?: string | null
  backdropUrl?: string | null
  variant: 'poster' | 'wide'
}>()

const src = computed(() => (props.variant === 'wide' ? props.backdropUrl : props.coverUrl))
const failed = ref(false)
watch(src, () => (failed.value = false))
</script>

<template>
  <img
    v-if="src && !failed"
    :src="src"
    alt=""
    :loading="variant === 'poster' ? 'lazy' : 'eager'"
    decoding="async"
    @error="failed = true"
  />
  <PosterArt v-else :title="title" :variant="variant" />
</template>

<style scoped>
img {
  width: 100%;
  height: 100%;
  background: var(--surface-raised);
  object-fit: cover;
}
</style>
