<script setup lang="ts">
import { Brain, House, LayoutGrid, LogOut, MessageCircle, Plus, Wallet } from '@lucide/vue'
import { onMounted, onUnmounted, ref } from 'vue'
import { useAddGame } from '@/composables/useAddGame'
import { authEnabled, useAuth } from '@/composables/useAuth'
import BrandMark from './BrandMark.vue'

const LINKS = [
  { to: '/', label: 'Início', icon: House },
  { to: '/biblioteca', label: 'Biblioteca', icon: LayoutGrid },
  { to: '/chat', label: 'Chat', icon: MessageCircle },
  { to: '/memorias', label: 'Memórias', icon: Brain },
]
const SPENDING = { to: '/gastos', label: 'Gastos' }

const { openAddGame } = useAddGame()
const { signOut } = useAuth()

const scrolled = ref(false)
const onScroll = () => (scrolled.value = window.scrollY > 12)
onMounted(() => window.addEventListener('scroll', onScroll, { passive: true }))
onUnmounted(() => window.removeEventListener('scroll', onScroll))
</script>

<template>
  <header class="top" :class="{ scrolled }">
    <RouterLink to="/" class="home"><BrandMark /></RouterLink>
    <nav class="links" aria-label="Principal">
      <RouterLink v-for="link in [...LINKS, SPENDING]" :key="link.to" :to="link.to">
        {{ link.label }}
      </RouterLink>
    </nav>
    <!-- A barra de baixo só tem cinco lugares, então no celular Gastos fica aqui. -->
    <RouterLink :to="SPENDING.to" class="spending">
      <Wallet aria-hidden="true" /> {{ SPENDING.label }}
    </RouterLink>
    <button type="button" class="btn add" @click="openAddGame">
      <Plus aria-hidden="true" /> Adicionar
    </button>
    <button
      v-if="authEnabled"
      type="button"
      class="icon-btn"
      aria-label="Sair da conta"
      title="Sair"
      @click="signOut"
    >
      <LogOut aria-hidden="true" />
    </button>
  </header>

  <nav class="bottom" aria-label="Principal">
    <RouterLink v-for="link in LINKS.slice(0, 2)" :key="link.to" :to="link.to">
      <component :is="link.icon" aria-hidden="true" /> {{ link.label }}
    </RouterLink>
    <button type="button" @click="openAddGame">
      <span class="plus"><Plus aria-hidden="true" /></span> Adicionar
    </button>
    <RouterLink v-for="link in LINKS.slice(2)" :key="link.to" :to="link.to">
      <component :is="link.icon" aria-hidden="true" /> {{ link.label }}
    </RouterLink>
  </nav>
</template>

<style scoped>
.top {
  position: fixed;
  z-index: 20;
  top: 0;
  right: 0;
  left: 0;
  display: flex;
  align-items: center;
  gap: 8px;
  height: var(--nav-height);
  padding-inline: var(--gutter);
  background: linear-gradient(rgb(var(--bg-rgb) / 0.8), transparent);
  transition: background-color 0.25s;
}

.top.scrolled {
  background-color: var(--bg);
}

.home {
  margin-right: 24px;
  text-decoration: none;
}

.links {
  display: flex;
  gap: 4px;
}

.links a {
  display: flex;
  align-items: center;
  height: 44px;
  padding-inline: 12px;
  color: #d3d6da;
  font-weight: 550;
  text-decoration: none;
  transition: color 0.15s;
}

.links a:hover {
  color: var(--text);
}

.links .router-link-exact-active {
  color: var(--text);
  font-weight: 750;
}

.add {
  margin-left: auto;
}

.spending {
  display: none;
  align-items: center;
  gap: 8px;
  min-height: 44px;
  padding-inline: 8px;
  font-size: 0.9375rem;
  font-weight: 600;
  text-decoration: none;
}

.spending svg {
  width: 20px;
  height: 20px;
}

.spending.router-link-active svg {
  color: var(--accent);
}

.bottom {
  display: none;
}

@media (max-width: 767px) {
  .links,
  .add {
    display: none;
  }

  .home {
    margin-right: auto;
  }

  .spending {
    display: flex;
  }

  .bottom {
    position: fixed;
    z-index: 20;
    right: 0;
    bottom: 0;
    left: 0;
    display: grid;
    grid-template-columns: repeat(5, 1fr);
    height: var(--bottom-nav-height);
    padding-bottom: env(safe-area-inset-bottom);
    border-top: 1px solid var(--line);
    background: var(--bg);
  }

  .bottom > * {
    display: flex;
    flex-direction: column;
    align-items: center;
    justify-content: center;
    gap: 4px;
    color: var(--text-muted);
    font-size: 0.75rem;
    font-weight: 600;
    text-decoration: none;
  }

  .bottom :focus-visible {
    outline-offset: -3px;
  }

  .bottom svg {
    width: 22px;
    height: 22px;
  }

  .bottom .router-link-exact-active {
    color: var(--text);
  }

  .bottom .router-link-exact-active svg {
    color: var(--accent);
  }

  .plus {
    padding: 1px 10px;
    border-radius: 12px;
    background: var(--text);
    color: var(--bg);
  }

  .plus svg {
    width: 20px;
    height: 20px;
  }
}
</style>
