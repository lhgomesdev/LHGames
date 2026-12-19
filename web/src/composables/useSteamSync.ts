import { ref } from 'vue'
import { api } from '@/api'
import { useLibrary } from './useLibrary'
import { useToasts } from './useToasts'

// Quem decide se está na hora é a API. Aqui só evitamos perguntar a cada troca de aba.
const CHECK_INTERVAL_MS = 60 * 60 * 1000

const lastSyncedAt = ref<string | null>(null)
let lastCheck = -Infinity

const { refresh } = useLibrary()
const { notify } = useToasts()

/** Roda em segundo plano: se falhar, a próxima visita tenta de novo sem incomodar. */
async function syncSteam() {
  if (Date.now() - lastCheck < CHECK_INTERVAL_MS) return
  lastCheck = Date.now()
  try {
    const { synced, updated, synced_at } = await api.steam.sync()
    lastSyncedAt.value = synced_at
    // As conquistas podem mudar mesmo quando nenhuma hora aumentou.
    if (synced) await refresh({ silent: true })
    if (updated > 0) {
      const games = updated === 1 ? '1 jogo' : `${updated} jogos`
      notify(`Horas de ${games} atualizadas pela Steam.`)
    }
  } catch {
    // Nada a fazer: a biblioteca na tela continua valendo.
  }
}

export function useSteamSync() {
  return { lastSyncedAt, syncSteam }
}
