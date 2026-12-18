import { onScopeDispose, ref, watch, type Ref } from 'vue'
import { api } from '@/api'
import { errorMessage } from '@/api/client'
import type { CatalogGame } from '@/api/types'

const DEBOUNCE_MS = 300
const MIN_LENGTH = 2

/** Busca enquanto se digita; cada tecla cancela a busca anterior. */
export function useCatalogSearch(query: Ref<string>) {
  const results = ref<CatalogGame[]>([])
  const state = ref<'idle' | 'loading' | 'ready' | 'error'>('idle')
  const error = ref('')

  let controller: AbortController | undefined
  let timer: ReturnType<typeof setTimeout> | undefined

  function cancel() {
    clearTimeout(timer)
    controller?.abort()
  }

  async function run(term: string) {
    const current = (controller = new AbortController())
    try {
      const found = await api.catalog.search(term, current.signal)
      if (current.signal.aborted) return
      results.value = found
      state.value = 'ready'
    } catch (cause) {
      if (current.signal.aborted) return
      results.value = []
      error.value = errorMessage(cause)
      state.value = 'error'
    }
  }

  function search() {
    cancel()
    const term = query.value.trim()
    if (term.length < MIN_LENGTH) {
      results.value = []
      state.value = 'idle'
      return
    }
    state.value = 'loading'
    timer = setTimeout(() => run(term), DEBOUNCE_MS)
  }

  watch(query, search)
  onScopeDispose(cancel)

  return { results, state, error, search }
}
