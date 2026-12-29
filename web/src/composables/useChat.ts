import { ref } from 'vue'
import { api } from '@/api'
import { ApiError, errorMessage } from '@/api/client'
import type { ChatMessage, Proposal } from '@/api/types'
import { useLibrary } from './useLibrary'
import { useSpending } from './useSpending'
import { useToasts } from './useToasts'

const messages = ref<ChatMessage[]>([])
const state = ref<'loading' | 'ready' | 'error'>('loading')
const error = ref('')
const draft = ref('')
const sending = ref(false)
const sendError = ref('')

const { notifyError } = useToasts()
const library = useLibrary()
const spending = useSpending()

async function load() {
  // Voltar para a tela durante um envio não pode apagar a mensagem em andamento.
  if (sending.value) return
  if (state.value === 'error') state.value = 'loading'
  try {
    messages.value = await api.chat.list()
    state.value = 'ready'
  } catch (cause) {
    error.value = errorMessage(cause)
    if (state.value !== 'ready') state.value = 'error'
  }
}

async function send(text = draft.value) {
  const content = text.trim()
  if (!content || sending.value) return

  const own: ChatMessage = {
    id: crypto.randomUUID(),
    role: 'user',
    content,
    proposals: [],
    trace: null,
    created_at: new Date().toISOString(),
  }
  messages.value.push(own)
  draft.value = ''
  sendError.value = ''
  sending.value = true
  try {
    messages.value.push(await api.chat.send(content))
  } catch (cause) {
    messages.value = messages.value.filter((message) => message.id !== own.id)
    // Devolve o texto sem atropelar o que tiver sido escrito durante a espera.
    draft.value = draft.value.trim() ? `${content}\n${draft.value}` : content
    sendError.value = errorMessage(cause)
  } finally {
    sending.value = false
  }
}

async function clear() {
  try {
    await api.chat.clear()
    messages.value = []
    sendError.value = ''
  } catch (cause) {
    notifyError(`A conversa não foi apagada. ${errorMessage(cause)}`)
  }
}

async function resolveProposal(request: Promise<Proposal>): Promise<Proposal | null> {
  try {
    const resolved = await request
    for (const message of messages.value) {
      message.proposals = message.proposals.map((item) =>
        item.id === resolved.id ? resolved : item,
      )
    }
    return resolved
  } catch (cause) {
    notifyError(errorMessage(cause))
    // 409: a proposta já foi resolvida em outro lugar; a lista traz o estado atual.
    if (cause instanceof ApiError && cause.status === 409) await load()
    return null
  }
}

async function confirmProposal(proposal: Proposal, payload: Proposal['payload']) {
  const resolved = await resolveProposal(api.proposals.confirm(proposal.id, payload))
  if (resolved?.kind === 'add_game' || resolved?.kind === 'update_game') await library.refresh()
  if (resolved?.kind === 'add_game' || resolved?.kind === 'add_purchase') await spending.load()
}

async function dismissProposal(proposal: Proposal) {
  await resolveProposal(api.proposals.dismiss(proposal.id))
}

export function useChat() {
  return {
    messages,
    state,
    error,
    draft,
    sending,
    sendError,
    load,
    send,
    clear,
    confirmProposal,
    dismissProposal,
  }
}
