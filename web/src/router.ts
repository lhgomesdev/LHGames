import { createRouter, createWebHistory } from 'vue-router'
import { isAuthenticated } from '@/composables/useAuth'
import HomeView from '@/views/HomeView.vue'

declare module 'vue-router' {
  interface RouteMeta {
    title?: string
  }
}

export const router = createRouter({
  history: createWebHistory(),
  routes: [
    { path: '/', name: 'home', component: HomeView },
    {
      path: '/biblioteca',
      name: 'library',
      component: () => import('@/views/LibraryView.vue'),
      meta: { title: 'Biblioteca' },
    },
    {
      path: '/avaliar',
      name: 'rate',
      component: () => import('@/views/RateView.vue'),
      meta: { title: 'Avaliar' },
    },
    {
      path: '/gastos',
      name: 'spending',
      component: () => import('@/views/SpendingView.vue'),
      meta: { title: 'Gastos' },
    },
    {
      path: '/gastos/preencher',
      name: 'fill-prices',
      component: () => import('@/views/FillPricesView.vue'),
      meta: { title: 'Preencher valores' },
    },
    {
      path: '/chat',
      name: 'chat',
      component: () => import('@/views/ChatView.vue'),
      meta: { title: 'Chat' },
    },
    {
      path: '/memorias',
      name: 'memories',
      component: () => import('@/views/MemoriesView.vue'),
      meta: { title: 'Memórias' },
    },
    {
      path: '/login',
      name: 'login',
      component: () => import('@/views/LoginView.vue'),
      meta: { title: 'Entrar' },
    },
    { path: '/:path(.*)*', redirect: '/' },
  ],
  scrollBehavior(to, from, savedPosition) {
    // Abrir ou fechar um modal muda só a query e não deve mexer na rolagem.
    if (to.path === from.path) return false
    return savedPosition ?? { top: 0 }
  },
})

router.beforeEach(async (to) => {
  const authenticated = await isAuthenticated()
  if (to.name === 'login') return authenticated ? { name: 'home' } : true
  return authenticated || { name: 'login', query: { voltar: to.fullPath } }
})

router.afterEach((to) => {
  // A cor de cada tela fica em tokens.css.
  document.documentElement.dataset.screen = String(to.name)
  document.title = to.meta.title ? `${to.meta.title} · LHGames` : 'LHGames'
})
