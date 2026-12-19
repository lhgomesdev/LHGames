<script setup lang="ts">
import { Lock, Medal } from '@lucide/vue'
import { ref } from 'vue'
import type { Achievement } from '@/api/types'
import { formatNumber } from '@/lib/format'

defineProps<{ achievement: Achievement; highlighted?: boolean }>()

// Alguns ícones que a Steam informa não existem no servidor dela.
const iconFailed = ref(false)
</script>

<template>
  <li :class="{ highlighted, locked: !achievement.unlocked }">
    <img
      v-if="achievement.icon_url && !iconFailed"
      :src="achievement.icon_url"
      alt=""
      width="48"
      height="48"
      loading="lazy"
      decoding="async"
      @error="iconFailed = true"
    />
    <span v-else class="placeholder">
      <Medal v-if="achievement.unlocked" aria-hidden="true" />
      <Lock v-else aria-hidden="true" />
    </span>
    <div class="text">
      <p class="name">
        {{ achievement.name }}
        <span v-if="!achievement.unlocked" class="sr-only">(bloqueada)</span>
      </p>
      <p v-if="achievement.description" class="detail">{{ achievement.description }}</p>
      <p v-if="achievement.global_percent !== null" class="detail percent">
        {{ formatNumber(achievement.global_percent) }}% dos jogadores
      </p>
    </div>
  </li>
</template>

<style scoped>
/* Linhas fora da tela não são desenhadas: há jogos com mais de mil conquistas. */
li {
  display: flex;
  align-items: flex-start;
  gap: 14px;
  padding-block: 10px;
  content-visibility: auto;
  contain-intrinsic-height: auto 86px;
}

.highlighted {
  padding: 14px;
  border-radius: var(--radius);
  background: var(--surface-raised);
}

img,
.placeholder {
  flex: none;
  width: 48px;
  height: 48px;
  border-radius: 4px;
}

.placeholder {
  display: grid;
  place-items: center;
  background: var(--surface-raised);
  color: var(--text-muted);
}

.placeholder svg {
  width: 18px;
  height: 18px;
}

.text {
  min-width: 0;
  overflow-wrap: anywhere;
}

.name {
  font-weight: 650;
  line-height: 1.3;
}

.detail {
  margin-top: 2px;
  color: var(--text-muted);
  font-size: 0.875rem;
  line-height: 1.4;
}

.percent {
  font-variant-numeric: tabular-nums;
}

.highlighted .percent {
  color: var(--accent);
}

.highlighted .placeholder {
  background: var(--line);
}

.locked img {
  opacity: 0.55;
}

.locked .name {
  color: var(--text-muted);
}
</style>
