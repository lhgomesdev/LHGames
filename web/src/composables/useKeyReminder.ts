import { ref } from 'vue'
import { isDemo } from '@/demo/flag'

// A chave da IA no OpenRouter expira nesta data (definida ao criá-la, em 20/12/2026).
// Ao trocar de chave, atualize aqui; o aviso volta a aparecer 7 dias antes.
const KEY_EXPIRES_AT = Date.parse('2027-03-20T00:07:00-03:00')
const WARN_BEFORE_MS = 7 * 86_400_000
const SNOOZE_MS = 86_400_000
const SNOOZE_KEY = 'lhgames:key-reminder-until'
const KEYS_URL = 'https://openrouter.ai/settings/keys'

function isSnoozed(now: number): boolean {
  try {
    return now < Number(localStorage.getItem(SNOOZE_KEY))
  } catch {
    return false
  }
}

const now = Date.now()
const isOpen = ref(!isDemo && now >= KEY_EXPIRES_AT - WARN_BEFORE_MS && !isSnoozed(now))

export function useKeyReminder() {
  return {
    isOpen,
    keysUrl: KEYS_URL,
    expiresAt: new Date(KEY_EXPIRES_AT),
    daysLeft: Math.ceil((KEY_EXPIRES_AT - now) / 86_400_000),
    snooze() {
      isOpen.value = false
      try {
        localStorage.setItem(SNOOZE_KEY, String(Date.now() + SNOOZE_MS))
      } catch {
        // Sem armazenamento, o aviso só volta no próximo carregamento.
      }
    },
  }
}
