<script setup lang="ts">
import { ExternalLink } from '@lucide/vue'
import BaseDialog from '@/components/ui/BaseDialog.vue'
import { useKeyReminder } from '@/composables/useKeyReminder'

const { expiresAt, daysLeft, keysUrl, snooze } = useKeyReminder()

const date = expiresAt.toLocaleString('pt-BR', { dateStyle: 'long', timeStyle: 'short' })
</script>

<template>
  <BaseDialog labelledby="key-reminder-title" width="480px" @close="snooze">
    <div class="body">
      <h2 id="key-reminder-title">
        {{ daysLeft > 0 ? 'A chave da IA está perto de vencer' : 'A chave da IA venceu' }}
      </h2>
      <p>
        <template v-if="daysLeft > 0">
          Faltam {{ daysLeft }} {{ daysLeft === 1 ? 'dia' : 'dias' }}: ela vence em {{ date }}.
        </template>
        <template v-else>Ela venceu em {{ date }} e o chat deve ter parado de funcionar.</template>
      </p>
      <p class="muted">
        Veja quanto foi gasto e decida se o Claude Haiku 5.5 continua. Para seguir usando, crie
        uma chave nova e troque <code>AI_API_KEY</code> no Render.
      </p>
      <div class="actions">
        <a class="btn btn--primary" :href="keysUrl" target="_blank" rel="noopener" @click="snooze">
          Ver o uso da chave <ExternalLink aria-hidden="true" />
        </a>
        <button type="button" class="btn btn--quiet" @click="snooze">Lembrar amanhã</button>
      </div>
    </div>
  </BaseDialog>
</template>

<style scoped>
.body {
  display: grid;
  gap: 12px;
  padding: 28px 24px 24px;
}

h2 {
  padding-right: 40px;
  font-size: 1.375rem;
  font-weight: 700;
}

.actions {
  display: flex;
  flex-wrap: wrap;
  gap: 8px;
  margin-top: 8px;
}
</style>
