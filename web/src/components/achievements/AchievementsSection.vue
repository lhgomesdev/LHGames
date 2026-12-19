<script setup lang="ts">
import { RotateCw } from '@lucide/vue'
import { computed, nextTick, onBeforeUnmount, onMounted, ref, shallowRef, useTemplateRef } from 'vue'
import { api } from '@/api'
import { errorMessage } from '@/api/client'
import type { Achievement, Game } from '@/api/types'
import AchievementItem from './AchievementItem.vue'

const RAREST = 3
const PREVIEW = 6

const props = defineProps<{ gameId: string; count: NonNullable<Game['achievements']> }>()

const achievements = shallowRef<Achievement[]>([])
const state = ref<'loading' | 'ready' | 'error'>('loading')
const error = ref('')
const expanded = ref(false)
const section = useTemplateRef('section')
const list = useTemplateRef('list')

// A lista é mais nova que a contagem salva na última sincronização.
const total = computed(() => achievements.value.length || props.count.total)
const unlocked = computed(() =>
  achievements.value.length
    ? achievements.value.filter((item) => item.unlocked).length
    : props.count.unlocked,
)

// A API manda as desbloqueadas primeiro, da mais rara para a mais comum.
const rarest = computed(() =>
  achievements.value
    .slice(0, RAREST)
    .filter((item) => item.unlocked && item.global_percent !== null),
)
const others = computed(() => achievements.value.slice(rarest.value.length))
const visible = computed(() => (expanded.value ? others.value : others.value.slice(0, PREVIEW)))

async function load() {
  state.value = 'loading'
  try {
    achievements.value = await api.games.achievements(props.gameId)
    state.value = 'ready'
  } catch (cause) {
    error.value = errorMessage(cause)
    state.value = 'error'
  }
}

async function showAll() {
  expanded.value = true
  await nextTick()
  // O botão some; sem isto o foco do teclado voltaria ao começo da página.
  const firstNew = list.value?.children[PREVIEW] as HTMLElement | undefined
  firstNew?.setAttribute('tabindex', '-1')
  firstNew?.focus({ preventScroll: true })
}

// Só consulta a Steam quando a seção aparece na tela.
const observer = new IntersectionObserver(([entry]) => {
  if (!entry?.isIntersecting) return
  observer.disconnect()
  void load()
})
onMounted(() => section.value && observer.observe(section.value))
onBeforeUnmount(() => observer.disconnect())
</script>

<template>
  <section ref="section" aria-labelledby="achievements-title" :aria-busy="state === 'loading'">
    <div class="top">
      <h3 id="achievements-title">Conquistas</h3>
      <p>{{ unlocked }} de {{ total }}</p>
    </div>
    <div class="progress" aria-hidden="true">
      <span :style="{ width: `${(unlocked / total) * 100}%` }" />
    </div>

    <div v-if="state === 'loading'" class="loading" role="status">
      <span class="sr-only">Carregando conquistas</span>
      <div v-for="index in RAREST" :key="index" class="skeleton" />
    </div>

    <div v-else-if="state === 'error'" class="error" role="alert">
      <p>{{ error }}</p>
      <button type="button" class="btn" @click="load">
        <RotateCw aria-hidden="true" /> Tentar de novo
      </button>
    </div>

    <template v-else>
      <template v-if="rarest.length">
        <h4>Suas mais raras</h4>
        <ul class="rarest">
          <AchievementItem
            v-for="(achievement, index) in rarest"
            :key="index"
            :achievement="achievement"
            highlighted
          />
        </ul>
      </template>
      <ul v-if="others.length" ref="list" class="list">
        <AchievementItem
          v-for="(achievement, index) in visible"
          :key="index"
          :achievement="achievement"
        />
      </ul>
      <button
        v-if="visible.length < others.length"
        type="button"
        class="btn show-all"
        @click="showAll"
      >
        Ver todas ({{ total }})
      </button>
    </template>
  </section>
</template>

<style scoped>
.top {
  display: flex;
  align-items: baseline;
  justify-content: space-between;
  gap: 16px;
}

h3 {
  font-size: 1.25rem;
  font-weight: 750;
}

.top p {
  font-weight: 650;
  font-variant-numeric: tabular-nums;
}

.progress {
  height: 6px;
  margin-top: 12px;
  overflow: hidden;
  border-radius: 3px;
  background: var(--line);
}

.progress span {
  display: block;
  height: 100%;
  background: var(--accent);
}

h4 {
  margin: 24px 0 10px;
  font-size: 0.9375rem;
  font-weight: 650;
}

.rarest,
.loading {
  display: grid;
  grid-template-columns: repeat(3, 1fr);
  gap: 12px;
}

.loading {
  margin-top: 24px;
}

.loading .skeleton {
  height: 104px;
}

.list {
  display: grid;
  grid-template-columns: 1fr 1fr;
  column-gap: 28px;
  margin-top: 14px;
}

.show-all {
  width: 100%;
  margin-top: 14px;
}

.error {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  justify-content: space-between;
  gap: 12px 20px;
  margin-top: 20px;
}

.error p {
  max-width: 52ch;
}

@media (max-width: 767px) {
  .rarest,
  .loading,
  .list {
    grid-template-columns: 1fr;
  }

  .rarest {
    gap: 8px;
  }
}
</style>
