import { ref } from 'vue'
import { api } from '@/api'
import { errorMessage } from '@/api/client'
import type { Memory } from '@/api/types'

const memories = ref<Memory[]>([])
const state = ref<'loading' | 'ready' | 'error'>('loading')
const error = ref('')

async function load() {
  if (state.value === 'error') state.value = 'loading'
  try {
    memories.value = await api.memories.list()
    state.value = 'ready'
  } catch (cause) {
    error.value = errorMessage(cause)
    state.value = 'error'
  }
}

async function createMemory(content: string) {
  const memory = await api.memories.create(content)
  memories.value = [memory, ...memories.value]
}

async function updateMemory(id: string, content: string) {
  const updated = await api.memories.update(id, content)
  memories.value = memories.value.map((memory) => (memory.id === id ? updated : memory))
}

async function removeMemory(id: string) {
  await api.memories.remove(id)
  memories.value = memories.value.filter((memory) => memory.id !== id)
}

export function useMemories() {
  return { memories, state, error, load, createMemory, updateMemory, removeMemory }
}
