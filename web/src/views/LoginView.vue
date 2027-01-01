<script setup lang="ts">
import { LoaderCircle } from '@lucide/vue'
import { ref } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import PosterArt from '@/components/game/PosterArt.vue'
import BrandMark from '@/components/layout/BrandMark.vue'
import { useAuth } from '@/composables/useAuth'

// Títulos inventados: só servem de semente para as artes da parede de fundo.
const WALL = Array.from({ length: 60 }, (_, index) => `Fase ${index * 7 + 3}`)

const route = useRoute()
const router = useRouter()
const { signIn, sessionExpired } = useAuth()

const email = ref('')
const password = ref('')
const error = ref('')
const submitting = ref(false)
const year = new Date().getFullYear()

async function submit() {
  submitting.value = true
  error.value = (await signIn(email.value.trim(), password.value)) ?? ''
  submitting.value = false
  if (error.value) return
  const { voltar } = route.query
  // Só caminhos internos: "//site" levaria para fora.
  const target = typeof voltar === 'string' && /^\/(?!\/)/.test(voltar) ? voltar : '/'
  await router.replace(target)
}
</script>

<template>
  <div class="login">
    <div class="wall" aria-hidden="true">
      <PosterArt v-for="title in WALL" :key="title" :title="title" variant="wide" />
    </div>
    <form @submit.prevent="submit">
      <h1><BrandMark /></h1>
      <p v-if="sessionExpired && !error" class="notice" role="status">
        Sua sessão expirou. Entre de novo para continuar.
      </p>
      <div>
        <label for="email" class="label">E-mail</label>
        <input
          id="email"
          v-model="email"
          class="field"
          type="email"
          autocomplete="username"
          required
        />
      </div>
      <div>
        <label for="password" class="label">Senha</label>
        <input
          id="password"
          v-model="password"
          class="field"
          type="password"
          autocomplete="current-password"
          required
        />
      </div>
      <p v-if="error" class="form-error" role="alert">{{ error }}</p>
      <button type="submit" class="btn btn--primary" :disabled="submitting">
        <LoaderCircle v-if="submitting" class="spin" aria-hidden="true" />
        {{ submitting ? 'Entrando…' : 'Entrar' }}
      </button>
    </form>
    <p class="copyright">© {{ year }} Luiz Henrique Gomes</p>
  </div>
</template>

<style scoped>
.login {
  position: relative;
  display: grid;
  place-items: center;
  min-height: 100dvh;
  padding: 72px 16px 32px;
  overflow: hidden;
}

.wall {
  position: absolute;
  inset: -12%;
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(220px, 1fr));
  grid-auto-rows: max-content;
  gap: 12px;
  opacity: 0.22;
}

.wall > * {
  height: auto;
  aspect-ratio: 3 / 4;
}

form {
  position: relative;
  display: grid;
  gap: 20px;
  width: min(100%, 400px);
  padding: 36px 32px;
  border: 1px solid var(--line-strong);
  background: var(--bg);
}

h1 {
  margin-bottom: 8px;
  font-size: 1.25rem;
}

.copyright {
  position: absolute;
  bottom: 8px;
  padding: 2px 8px;
  background: var(--bg);
  color: var(--text-muted);
  font-size: 0.8125rem;
}

.btn {
  min-height: 50px;
  margin-top: 4px;
}
</style>
