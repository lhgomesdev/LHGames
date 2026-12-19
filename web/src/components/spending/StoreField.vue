<script setup lang="ts">
import { useId } from 'vue'
import { useSpending } from '@/composables/useSpending'

const store = defineModel<string>({ required: true })
defineProps<{ inputId: string }>()

const listId = useId()
const { stores } = useSpending()
</script>

<template>
  <input
    :id="inputId"
    v-model="store"
    class="field"
    :list="listId"
    maxlength="80"
    autocomplete="off"
    placeholder="Ex.: Steam"
  />
  <datalist :id="listId">
    <option v-for="name in stores" :key="name" :value="name" />
  </datalist>
</template>
