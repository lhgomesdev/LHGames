import { beforeEach, describe, expect, it, vi } from 'vitest'
import type { ChatMessage, Game, Memory, Recommendation, Spending } from '@/api/types'

describe('servidor da demonstração', () => {
  let handle: typeof import('@/demo/server').handle

  beforeEach(async () => {
    vi.resetModules()
    ;({ handle } = await import('@/demo/server'))
  })

  const games = () => handle<Game[]>('GET', '/games')

  it('só grava o cartão da IA depois da confirmação, e uma vez só', async () => {
    const before = (await games()).length
    const [, reply] = await handle<ChatMessage[]>('GET', '/chat/messages')
    const [add, memory] = reply!.proposals
    expect((await games()).length).toBe(before)

    await handle('POST', `/proposals/${add!.id}/confirm`, { payload: add!.payload })
    expect((await games()).map(({ title }) => title)).toContain('Firewatch')
    await expect(handle('POST', `/proposals/${add!.id}/confirm`, {})).rejects.toMatchObject({ status: 409 })

    const memories = (await handle<Memory[]>('GET', '/memories')).length
    await handle('POST', `/proposals/${memory!.id}/dismiss`)
    expect(await handle<Memory[]>('GET', '/memories')).toHaveLength(memories)
  })

  it('sugere só o que dá para jogar e respeita os recusados', async () => {
    const seen: string[] = []
    for (;;) {
      const body = { minutes: 60, mood: null, exclude_ids: seen }
      const next = await handle<Recommendation>('POST', '/play-next', body).catch((error) => {
        expect(error.status).toBe(404)
        return null
      })
      if (!next) break
      expect(['backlog', 'playing', 'paused']).toContain(next.game.status)
      expect(seen).not.toContain(next.game.id)
      seen.push(next.game.id)
    }
    expect(seen).toHaveLength(5)
  })

  it('edita jogo, recusa duplicado e mantém a compra ao remover o jogo', async () => {
    const hades = (await games()).find(({ title }) => title === 'Hades')!
    expect(await handle<Game>('PATCH', `/games/${hades.id}`, { rating: 10 })).toMatchObject({ rating: 10 })
    await expect(handle('POST', '/games', hades)).rejects.toMatchObject({ status: 409 })
    await handle('DELETE', `/games/${hades.id}`)
    const { purchases } = await handle<Spending>('GET', '/spending')
    expect(purchases.find(({ title }) => title === 'Hades')).toMatchObject({ game_id: null })
  })

  it('a resposta é uma cópia: mexer nela não altera o servidor', async () => {
    ;(await games())[0]!.title = 'alterado'
    expect((await games())[0]!.title).not.toBe('alterado')
  })
})
