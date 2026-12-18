<script setup lang="ts">
import { useId } from 'vue'
import { useLibrary } from '@/composables/useLibrary'

const platform = defineModel<string>({ required: true })
defineProps<{ inputId: string }>()

const listId = useId()
const { platforms } = useLibrary()
</script>

<template>
  <input
    :id="inputId"
    v-model="platform"
    class="field"
    :list="listId"
    maxlength="80"
    autocomplete="off"
    placeholder="Ex.: PC, Switch, PS5"
  />
  <datalist :id="listId">
    <option v-for="name in platforms" :key="name" :value="name" />
  </datalist>
</template>
