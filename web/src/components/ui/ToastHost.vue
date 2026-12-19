<script setup lang="ts">
import { CircleAlert, X } from '@lucide/vue'
import { useRoute } from 'vue-router'
import { useToasts, type Toast } from '@/composables/useToasts'

const { toasts, dismissToast } = useToasts()
const route = useRoute()

function runAction(toast: Toast) {
  toast.action?.run()
  dismissToast(toast.id)
}
</script>

<template>
  <!-- Em Avaliar os botões ficam embaixo, então os avisos vão para o topo. -->
  <div class="host" :class="{ top: route.name === 'rate' }" role="status" aria-live="polite">
    <TransitionGroup name="toast">
      <div v-for="toast in toasts" :key="toast.id" class="toast" :class="toast.kind">
        <CircleAlert v-if="toast.kind === 'error'" class="alert" aria-hidden="true" />
        <p>{{ toast.message }}</p>
        <button v-if="toast.action" type="button" class="action" @click="runAction(toast)">
          {{ toast.action.label }}
        </button>
        <button
          type="button"
          class="icon-btn"
          aria-label="Dispensar aviso"
          @click="dismissToast(toast.id)"
        >
          <X aria-hidden="true" />
        </button>
      </div>
    </TransitionGroup>
  </div>
</template>

<style scoped>
.host {
  position: fixed;
  z-index: 40;
  right: 0;
  bottom: calc(var(--bottom-nav-height) + 16px);
  left: 0;
  display: grid;
  justify-items: center;
  gap: 8px;
  padding-inline: 16px;
  pointer-events: none;
}

.host.top {
  top: calc(var(--nav-height) + 8px);
  bottom: auto;
}

.toast {
  display: flex;
  align-items: center;
  gap: 12px;
  max-width: 520px;
  padding: 6px 6px 6px 18px;
  border-radius: 8px;
  background: var(--text);
  color: var(--bg);
  box-shadow: 0 12px 32px rgb(0 0 0 / 0.5);
  font-weight: 550;
  line-height: 1.35;
  pointer-events: auto;
}

.toast p {
  padding-block: 8px;
}

.toast.error {
  background: #ffd9d2;
  color: #3b0d05;
}

.alert {
  flex: none;
  width: 20px;
}

.action {
  min-height: 44px;
  padding-inline: 8px;
  font-weight: 750;
  text-decoration: underline;
  text-underline-offset: 3px;
  white-space: nowrap;
}

.toast :focus-visible {
  outline-color: currentcolor;
  outline-offset: -3px;
}

.toast .icon-btn {
  color: inherit;
}

.toast .icon-btn:hover {
  background: rgb(0 0 0 / 0.1);
  color: inherit;
}

.toast-enter-active,
.toast-leave-active {
  transition:
    opacity 0.2s,
    translate 0.2s var(--ease-out);
}

.toast-enter-from,
.toast-leave-to {
  opacity: 0;
  translate: 0 12px;
}
</style>
