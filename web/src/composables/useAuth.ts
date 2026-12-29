import { createClient, type Session } from '@supabase/supabase-js'
import { ref, shallowRef } from 'vue'
import { isDemo } from '@/demo/flag'

const url = import.meta.env.VITE_SUPABASE_URL
const anonKey = import.meta.env.VITE_SUPABASE_ANON_KEY

const supabase = url && anonKey && !isDemo ? createClient(url, anonKey) : null
const session = shallowRef<Session | null>(null)
const sessionExpired = ref(false)

/** Sem as variáveis do Supabase o app roda em modo local, sem login. */
export const authEnabled = supabase !== null

const restored = supabase
  ? supabase.auth.getSession().then(({ data }) => {
      session.value = data.session
      supabase.auth.onAuthStateChange((_event, current) => (session.value = current))
    })
  : Promise.resolve()

export async function isAuthenticated(): Promise<boolean> {
  await restored
  return !authEnabled || session.value !== null
}

export async function getAccessToken(): Promise<string | null> {
  if (!supabase) return null
  // getSession renova o token vencido antes de devolver.
  const { data } = await supabase.auth.getSession()
  return data.session?.access_token ?? null
}

export function expireSession() {
  if (!supabase) return
  sessionExpired.value = true
  session.value = null
  void supabase.auth.signOut({ scope: 'local' })
}

async function signIn(email: string, password: string): Promise<string | null> {
  if (!supabase) return null
  const { data, error } = await supabase.auth.signInWithPassword({ email, password })
  if (!error) {
    session.value = data.session
    sessionExpired.value = false
    return null
  }
  if (error.code === 'invalid_credentials') return 'E-mail ou senha incorretos.'
  if (error.status === 429) return 'Muitas tentativas. Espere um pouco e tente de novo.'
  return 'Não deu para entrar agora. Confira a conexão e tente de novo.'
}

async function signOut() {
  await supabase?.auth.signOut({ scope: 'local' })
  // Recarregar descarta da memória tudo que foi carregado na sessão.
  window.location.assign('/login')
}

export function useAuth() {
  return { session, sessionExpired, signIn, signOut }
}
