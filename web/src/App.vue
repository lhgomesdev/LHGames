<script setup lang="ts">
import { computed, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import AddGameModal from '@/components/add/AddGameModal.vue'
import GameDetailsModal from '@/components/game/GameDetailsModal.vue'
import AppNav from '@/components/layout/AppNav.vue'
import KeyReminderDialog from '@/components/layout/KeyReminderDialog.vue'
import StatusBar from '@/components/layout/StatusBar.vue'
import ServerStatus from '@/components/layout/ServerStatus.vue'
import SteamImportModal from '@/components/steam/SteamImportModal.vue'
import ToastHost from '@/components/ui/ToastHost.vue'
import { useAddGame } from '@/composables/useAddGame'
import { useAuth } from '@/composables/useAuth'
import { useGameModal } from '@/composables/useGameModal'
import { useKeyReminder } from '@/composables/useKeyReminder'
import { useServer } from '@/composables/useServer'
import { useSteamImport } from '@/composables/useSteamImport'
import { useSteamSync } from '@/composables/useSteamSync'
import { isDemo } from '@/demo/flag'

const route = useRoute()
const router = useRouter()
const { isDown } = useServer()
const { session } = useAuth()
const { openGameId } = useGameModal()
const { isOpen: isAddOpen } = useAddGame()
const { isOpen: isReminderOpen } = useKeyReminder()
const { isOpen: isSteamOpen, isAvailable: hasSteam } = useSteamImport()
const { syncSteam } = useSteamSync()

const isApp = computed(() => Boolean(route.name) && route.name !== 'login')
const isDialogOpen = computed(
  () =>
    isApp.value &&
    !isDown.value &&
    (isReminderOpen.value ||
      openGameId.value !== null ||
      isAddOpen.value ||
      isSteamOpen.value),
)

// Fora do login o roteador já garantiu a sessão, e `hasSteam` só vale com o servidor de pé.
const canSync = computed(() => isApp.value && hasSteam.value)
function syncWhenVisible() {
  if (canSync.value && !document.hidden) void syncSteam()
}
watch(canSync, syncWhenVisible, { immediate: true })
document.addEventListener('visibilitychange', syncWhenVisible)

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
    <p v-if="isDemo" class="demo">
      Demonstração com dados fictícios. Recarregar a página desfaz as mudanças.
    </p>
  </main>
  <StatusBar v-if="isApp" />
  <ServerStatus v-if="isDown" :slim="!isApp" />
  <template v-if="isDialogOpen">
    <KeyReminderDialog v-if="isReminderOpen" />
    <AddGameModal v-else-if="isAddOpen" />
    <SteamImportModal v-else-if="isSteamOpen" />
    <GameDetailsModal v-else-if="openGameId" :game-id="openGameId" />
  </template>
  <ToastHost v-else />
</template>

<style scoped>
main:focus {
  outline: none;
}

.demo {
  padding: 24px 16px;
  text-align: center;
  opacity: 0.75;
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
  background: var(--text);
  color: var(--bg);
  font-weight: 650;
  translate: 0 -80px;
}

.skip:focus {
  translate: 0 0;
}
</style>
