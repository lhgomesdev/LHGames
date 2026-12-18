import { computed } from 'vue'
import { useRoute, useRouter } from 'vue-router'

/** O jogo aberto mora na URL (?jogo=id), para o botão voltar fechar o modal. */
export function useGameModal() {
  const route = useRoute()
  const router = useRouter()

  const openGameId = computed(() =>
    typeof route.query.jogo === 'string' ? route.query.jogo : null,
  )

  function openGame(id: string) {
    void router.push({ query: { ...route.query, jogo: id }, state: { openedInApp: true } })
  }

  function closeGame() {
    if (window.history.state?.openedInApp) return router.back()
    const { jogo: _, ...query } = route.query
    void router.replace({ query })
  }

  return { openGameId, openGame, closeGame }
}
