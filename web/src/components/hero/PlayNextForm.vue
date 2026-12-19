<script setup lang="ts">
import { LoaderCircle, Shuffle } from '@lucide/vue'
import DevModeToggle from '@/components/dev/DevModeToggle.vue'
import { usePlayNext } from '@/composables/usePlayNext'

const TIMES = [
  { minutes: 30, label: '30 min' },
  { minutes: 60, label: '1h' },
  { minutes: 120, label: '2h' },
  { minutes: null, label: 'Sem pressa' },
]
const MOODS = ['Relaxar', 'História', 'Desafio', 'Algo rápido', 'Com amigos']

const { minutes, mood, moodDetails, asking, error, ask } = usePlayNext()
</script>

<template>
  <form @submit.prevent="ask">
    <h1>O que jogo hoje?</h1>

    <div class="group" role="group" aria-labelledby="time-label">
      <p id="time-label">Quanto tempo você tem</p>
      <div class="chips">
        <button
          v-for="time in TIMES"
          :key="time.label"
          type="button"
          class="chip"
          :aria-pressed="minutes === time.minutes"
          @click="minutes = time.minutes"
        >
          {{ time.label }}
        </button>
      </div>
    </div>

    <div class="group" role="group" aria-labelledby="mood-label">
      <p id="mood-label">Clima de hoje</p>
      <div class="chips">
        <button
          v-for="option in MOODS"
          :key="option"
          type="button"
          class="chip"
          :aria-pressed="mood === option"
          @click="mood = mood === option ? null : option"
        >
          {{ option }}
        </button>
      </div>
      <input
        v-model="moodDetails"
        class="field"
        aria-label="Mais algum detalhe (opcional)"
        placeholder="Ou descreva: algo curto, sem terror…"
        maxlength="150"
        autocomplete="off"
      />
    </div>

    <div class="actions">
      <button type="submit" class="btn btn--primary submit" :disabled="asking">
        <LoaderCircle v-if="asking" class="spin" aria-hidden="true" />
        <Shuffle v-else aria-hidden="true" />
        {{ asking ? 'Escolhendo…' : 'Escolher um jogo' }}
      </button>
      <DevModeToggle />
    </div>
    <p v-if="error" class="form-error" role="alert">{{ error }}</p>
  </form>
</template>

<style scoped>
h1 {
  font-size: clamp(2.375rem, 5.4vw, 4.5rem);
  font-weight: 850;
  font-stretch: 118%;
  letter-spacing: -0.035em;
  line-height: 0.98;
}

.group {
  margin-top: 24px;
}

.group p {
  margin-bottom: 10px;
  font-weight: 600;
}

.chips {
  display: flex;
  flex-wrap: wrap;
  gap: 8px;
}

.chip:not([aria-pressed='true']) {
  background: rgb(var(--bg-rgb) / 0.6);
}

.field {
  max-width: 440px;
  margin-top: 12px;
}

.actions {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 8px;
  margin-top: 28px;
}

.submit {
  min-height: 52px;
  padding-inline: 26px;
  font-size: 1.0625rem;
}

.form-error {
  margin-top: 12px;
}

@media (max-width: 767px) {
  .submit {
    width: 100%;
  }
}
</style>
