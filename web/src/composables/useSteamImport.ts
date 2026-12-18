import { computed, ref } from 'vue'
import { useServer } from './useServer'

const isOpen = ref(false)

export function useSteamImport() {
  const { health } = useServer()
  return {
    isOpen,
    isAvailable: computed(() => health.value?.steam === true),
    openSteamImport: () => (isOpen.value = true),
    closeSteamImport: () => (isOpen.value = false),
  }
}
