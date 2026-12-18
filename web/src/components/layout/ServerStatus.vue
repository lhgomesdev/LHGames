<script setup lang="ts">
import { LoaderCircle, RotateCw } from '@lucide/vue'
import { useServer, wakeServer } from '@/composables/useServer'

/** `slim` é uma faixa discreta, para não cobrir o login; sem ele, ocupa a página. */
defineProps<{ slim?: boolean }>()

const { state } = useServer()
</script>

<template>
  <div class="server" :class="{ slim }" role="status">
    <template v-if="state === 'failed'">
      <p class="title">O servidor não respondeu</p>
      <p v-if="!slim" class="muted">Ele pode estar fora do ar. Espere um pouco e tente de novo.</p>
      <button type="button" class="btn" @click="wakeServer">
        <RotateCw aria-hidden="true" /> Tentar de novo
      </button>
    </template>
    <template v-else>
      <LoaderCircle class="spin" aria-hidden="true" />
      <p class="title">Acordando o servidor, leva até um minuto</p>
      <p v-if="!slim" class="muted">Ele dorme quando ninguém usa. A página abre sozinha.</p>
    </template>
  </div>
</template>

<style scoped>
.server {
  position: fixed;
  z-index: 10;
  inset: 0;
  display: grid;
  align-content: center;
  justify-items: center;
  gap: 12px;
  padding: 24px;
  background: var(--bg);
  text-align: center;
}

.title {
  font-size: 1.375rem;
  font-weight: 700;
}

.spin {
  width: 28px;
  height: 28px;
  margin-bottom: 8px;
  color: var(--accent);
}

.btn {
  margin-top: 12px;
}

.slim {
  inset: 0 0 auto;
  display: flex;
  flex-wrap: wrap;
  justify-content: center;
  gap: 8px 12px;
  padding: 10px 16px;
  background: var(--surface-raised);
}

.slim .title {
  font-size: 0.9375rem;
  font-weight: 550;
}

.slim .spin {
  width: 18px;
  height: 18px;
  margin: 0;
}

.slim .btn {
  margin: 0;
  background: var(--bg);
}
</style>
