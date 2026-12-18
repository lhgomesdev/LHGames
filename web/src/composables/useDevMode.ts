import { ref, watch } from 'vue'

const STORAGE_KEY = 'lhgames:dev'

/** Mostra como a IA chegou a cada resposta, no chat e no "O que jogo hoje?". */
const devMode = ref(localStorage.getItem(STORAGE_KEY) === '1')

watch(devMode, (enabled) => {
  if (enabled) localStorage.setItem(STORAGE_KEY, '1')
  else localStorage.removeItem(STORAGE_KEY)
})

export const useDevMode = () => ({ devMode })
