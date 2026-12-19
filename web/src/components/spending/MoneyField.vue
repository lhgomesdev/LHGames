<script setup lang="ts">
import { useTemplateRef } from 'vue'

const text = defineModel<string>({ required: true })
defineProps<{ inputId: string; error?: string }>()

const input = useTemplateRef('input')
defineExpose({ focus: () => input.value?.focus() })
</script>

<template>
  <div>
    <div class="money">
      <span aria-hidden="true">R$</span>
      <input
        :id="inputId"
        ref="input"
        v-model="text"
        class="field"
        inputmode="decimal"
        autocomplete="off"
        maxlength="20"
        placeholder="0,00"
        :aria-invalid="error ? true : undefined"
        :aria-describedby="error ? `${inputId}-error` : undefined"
      />
    </div>
    <p v-if="error" :id="`${inputId}-error`" class="form-error" role="alert">{{ error }}</p>
  </div>
</template>

<style scoped>
.money {
  position: relative;
}

span {
  position: absolute;
  top: 50%;
  left: 13px;
  color: var(--text-muted);
  pointer-events: none;
  translate: 0 -50%;
}

.field {
  padding-left: 2.75em;
}

.form-error {
  margin-top: 6px;
  font-size: 0.9375rem;
}
</style>
