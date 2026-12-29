import { computed, ref } from 'vue'
import { API_BASE } from '@/api/base'
import type { Health } from '@/api/types'
import { isDemo } from '@/demo/flag'

const WAKING_AFTER_MS = 2_000
const RETRY_DELAY_MS = 2_000
const ATTEMPT_TIMEOUT_MS = 45_000
const GIVE_UP_AFTER_MS = 120_000

type ServerState = 'connecting' | 'waking' | 'ready' | 'failed'

const state = ref<ServerState>('connecting')
const health = ref<Health | null>(null)

let markReady: () => void
const ready = new Promise<void>((resolve) => (markReady = resolve))

export const whenServerReady = () => ready

async function checkHealth(): Promise<Health | null> {
  if (isDemo) return { status: 'ok', ai: true, catalog: 'sample', steam: false }
  try {
    const response = await fetch(`${API_BASE}/health`, {
      signal: AbortSignal.timeout(ATTEMPT_TIMEOUT_MS),
    })
    const body: Health = await response.json()
    return response.ok && body.status === 'ok' ? body : null
  } catch {
    return null
  }
}

export async function wakeServer() {
  state.value = 'connecting'
  const deadline = Date.now() + GIVE_UP_AFTER_MS
  const wakingTimer = setTimeout(() => (state.value = 'waking'), WAKING_AFTER_MS)

  while (!health.value && Date.now() < deadline) {
    health.value = await checkHealth()
    if (!health.value) await new Promise((resolve) => setTimeout(resolve, RETRY_DELAY_MS))
  }

  clearTimeout(wakingTimer)
  state.value = health.value ? 'ready' : 'failed'
  if (health.value) markReady()
}

export function useServer() {
  return {
    state,
    health,
    isDown: computed(() => state.value === 'waking' || state.value === 'failed'),
  }
}
