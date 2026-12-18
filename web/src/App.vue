<script setup lang="ts">
import { computed, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import AddGameModal from '@/components/add/AddGameModal.vue'
import GameDetailsModal from '@/components/game/GameDetailsModal.vue'
import AppNav from '@/components/layout/AppNav.vue'
import ServerStatus from '@/components/layout/ServerStatus.vue'
import ToastHost from '@/components/ui/ToastHost.vue'
import { useAddGame } from '@/composables/useAddGame'
import { useAuth } from '@/composables/useAuth'
import { useGameModal } from '@/composables/useGameModal'
import { useServer } from '@/composables/useServer'

const route = useRoute()
const router = useRouter()
const { isDown } = useServer()
const { session } = useAuth()
const { openGameId } = useGameModal()
const { isOpen: isAddOpen } = useAddGame()

const isApp = computed(() => Boolean(route.name) && route.name !== 'login')
const isDialogOpen = computed(
  () => isApp.value && !isDown.value && (openGameId.value !== null || isAddOpen.value),
)

watch(session, (current) => {
  if (!current && isApp.value) {
    void router.push({ name: 'login', query: { voltar: route.fullPath } })
  }
})
</script>

<template>
  <template v-if="isApp">
    <a href="#conteudo" class="skip">Pular para o conteúdo</a>
    <AppNav />
  </template>
  <main id="conteudo" tabindex="-1" :class="{ app: isApp }" :inert="isApp && isDown">
    <RouterView />
  </main>
  <ServerStatus v-if="isDown" :slim="!isApp" />
  <template v-if="isDialogOpen">
    <AddGameModal v-if="isAddOpen" />
    <GameDetailsModal v-else-if="openGameId" :game-id="openGameId" />
  </template>
  <ToastHost v-else />
</template>

<style scoped>
main:focus {
  outline: none;
}

main.app {
  padding-bottom: var(--bottom-nav-height);
}

.skip {
  position: fixed;
  z-index: 30;
  top: 12px;
  left: 12px;
  padding: 10px 16px;
  border-radius: var(--radius);
  background: var(--text);
  color: var(--bg);
  font-weight: 650;
  translate: 0 -80px;
}

.skip:focus {
  translate: 0 0;
}
</style>
