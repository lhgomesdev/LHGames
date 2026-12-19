import { ref } from 'vue'
import { api } from '@/api'
import { ApiError, errorMessage } from '@/api/client'
import type { Recommendation } from '@/api/types'
import { useLibrary } from './useLibrary'
import { useToasts } from './useToasts'

const minutes = ref<number | null>(null)
const mood = ref<string | null>(null)
const moodDetails = ref('')
const recommendation = ref<Recommendation | null>(null)
const asking = ref(false)
const error = ref('')
const exhausted = ref(false)
const rejectedIds = ref<string[]>([])

const library = useLibrary()
const { notify } = useToasts()

async function ask() {
  asking.value = true
  error.value = ''
  exhausted.value = false
  try {
    recommendation.value = await api.playNext.ask({
      minutes: minutes.value,
      mood: [mood.value, moodDetails.value.trim()].filter(Boolean).join(', ') || null,
      exclude_ids: rejectedIds.value,
    })
  } catch (cause) {
    error.value = errorMessage(cause)
    exhausted.value =
      cause instanceof ApiError && cause.status === 404 && rejectedIds.value.length > 0
  } finally {
    asking.value = false
  }
}

/** O feedback só ajuda nas próximas escolhas: se falhar, não atrapalha quem quer jogar. */
function sendFeedback(id: string, accepted: boolean) {
  api.playNext.feedback(id, accepted).catch(() => {})
}

async function accept() {
  const current = recommendation.value
  if (!current) return
  const status = library.games.value.find((game) => game.id === current.game.id)?.status
  const isEndless = status === 'endless'
  const isReady = status === 'playing' || isEndless
  if (!isReady && !(await library.updateGame(current.game.id, { status: 'playing' }))) return
  sendFeedback(current.id, true)
  reset()
  notify(isEndless ? 'Bom jogo!' : `Bom jogo! ${current.game.title} está em Continuar jogando.`)
}

async function reject() {
  const current = recommendation.value
  if (!current) return
  if (!rejectedIds.value.includes(current.game.id)) {
    sendFeedback(current.id, false)
    rejectedIds.value.push(current.game.id)
  }
  await ask()
}

async function startOver() {
  rejectedIds.value = []
  await ask()
}

function reset() {
  recommendation.value = null
  rejectedIds.value = []
  error.value = ''
  exhausted.value = false
}

export function usePlayNext() {
  return {
    minutes,
    mood,
    moodDetails,
    recommendation,
    asking,
    error,
    exhausted,
    ask,
    accept,
    reject,
    startOver,
    reset,
  }
}
