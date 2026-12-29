import { expireSession, getAccessToken } from '@/composables/useAuth'
import { whenServerReady } from '@/composables/useServer'
import { isDemo } from '@/demo/flag'
import { API_BASE } from './base'

export class ApiError extends Error {
  readonly status: number

  constructor(status: number, message: string) {
    super(message)
    this.status = status
  }
}

interface RequestOptions {
  method?: 'GET' | 'POST' | 'PUT' | 'PATCH' | 'DELETE'
  body?: unknown
  signal?: AbortSignal
}

export async function request<T>(path: string, options: RequestOptions = {}): Promise<T> {
  const { method = 'GET', body, signal } = options
  if (isDemo) return (await import('@/demo/server')).handle<T>(method, path, body)
  // As telas podem pedir dados durante o cold start: a chamada só sai com o servidor de pé.
  await whenServerReady()
  const token = await getAccessToken()
  signal?.throwIfAborted()

  const headers: Record<string, string> = {}
  if (token) headers.Authorization = `Bearer ${token}`
  if (body !== undefined) headers['Content-Type'] = 'application/json'

  let response: Response
  try {
    response = await fetch(API_BASE + path, {
      method,
      headers,
      signal,
      body: body === undefined ? undefined : JSON.stringify(body),
    })
  } catch (error) {
    if (signal?.aborted) throw error
    throw new ApiError(0, 'Não deu para falar com o servidor. Confira a conexão e tente de novo.')
  }

  if (response.ok) return (response.status === 204 ? undefined : await response.json()) as T
  if (response.status === 401) expireSession()
  throw new ApiError(response.status, await readError(response))
}

async function readError(response: Response): Promise<string> {
  const detail = await response.json().then(
    (data: { detail?: unknown }) => data?.detail,
    () => undefined,
  )
  if (typeof detail === 'string') return detail
  if (Array.isArray(detail)) return 'Algum campo não foi aceito. Confira os dados e tente de novo.'
  return 'O servidor não conseguiu responder agora. Tente de novo em instantes.'
}

export function errorMessage(error: unknown): string {
  return error instanceof ApiError ? error.message : 'Algo deu errado. Tente de novo.'
}
