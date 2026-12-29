<script setup lang="ts">
import { computed, reactive, useId, watch } from 'vue'
import type { AddGamePayload } from '@/api/types'
import GameArt from '@/components/game/GameArt.vue'
import PlatformField from '@/components/game/PlatformField.vue'
import { statusLabel, STATUSES } from '@/lib/status'
import ProposalPurchases from './ProposalPurchases.vue'

const props = defineProps<{ payload: AddGamePayload; editable: boolean }>()
const emit = defineEmits<{ change: [payload: AddGamePayload]; valid: [valid: boolean] }>()

const id = useId()
const draft = reactive({ platform: props.payload.platform, status: props.payload.status })

const meta = computed(() =>
  [props.payload.release_year, props.payload.genres.slice(0, 2).join(', ')]
    .filter(Boolean)
    .join(' · '),
)

watch(draft, ({ platform, status }) => {
  emit('change', { ...props.payload, platform: platform.trim(), status })
  emit('valid', Boolean(platform.trim()))
})
</script>

<template>
  <div class="game">
    <div class="cover">
      <GameArt :title="payload.title" :cover-url="payload.cover_url" variant="poster" />
    </div>
    <div class="info">
      <p class="title">{{ payload.title }}</p>
      <p v-if="meta" class="muted">{{ meta }}</p>
      <div v-if="editable" class="fields">
        <div>
          <label :for="`${id}-platform`">Plataforma</label>
          <PlatformField v-model="draft.platform" :input-id="`${id}-platform`" />
        </div>
        <div>
          <label :for="`${id}-status`">Status</label>
          <select :id="`${id}-status`" v-model="draft.status" class="field">
            <option v-for="{ value, label } in STATUSES" :key="value" :value="value">
              {{ label }}
            </option>
          </select>
        </div>
      </div>
      <p v-else class="muted">{{ payload.platform }} · {{ statusLabel(payload.status) }}</p>
      <ProposalPurchases v-if="payload.purchases?.length" :purchases="payload.purchases" />
    </div>
  </div>
</template>

<style scoped>
.game {
  display: flex;
  gap: 16px;
}

.cover {
  flex: none;
  align-self: start;
  width: 92px;
  overflow: hidden;
  aspect-ratio: 3 / 4;
}

.info {
  flex: 1;
  min-width: 0;
}

.title {
  font-size: 1.125rem;
  font-weight: 700;
  line-height: 1.25;
}

.muted {
  margin-top: 2px;
  font-size: 0.9375rem;
}

.fields {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(140px, 1fr));
  gap: 10px;
  margin-top: 12px;
}

label {
  display: block;
  margin-bottom: 4px;
  font-size: 0.875rem;
  font-weight: 600;
}
</style>
