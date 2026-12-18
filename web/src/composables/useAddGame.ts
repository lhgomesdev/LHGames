import { ref } from 'vue'

const isOpen = ref(false)

export function useAddGame() {
  return {
    isOpen,
    openAddGame: () => (isOpen.value = true),
    closeAddGame: () => (isOpen.value = false),
  }
}
