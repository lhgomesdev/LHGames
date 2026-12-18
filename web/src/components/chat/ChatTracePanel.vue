<script setup lang="ts">
import { Check, ChevronRight, TriangleAlert, X } from '@lucide/vue'
import { computed } from 'vue'
import type { ChatTrace } from '@/api/types'
import { formatNumber } from '@/lib/format'

const props = defineProps<{ trace: ChatTrace | null }>()

const summary = computed(() => {
  if (!props.trace) return ''
  const { steps, duration_ms } = props.trace
  const tools = steps.flatMap((step) => step.tools)
  const errors = tools.filter((tool) => !tool.ok).length
  const tokens = steps.reduce((sum, step) => sum + step.input_tokens + step.output_tokens, 0)
  return [
    tools.length ? `${tools.length} ferramenta${tools.length > 1 ? 's' : ''}` : 'sem ferramentas',
    errors && `${errors} com erro`,
    formatDuration(duration_ms),
    `${tokens.toLocaleString('pt-BR')} tokens`,
  ]
    .filter(Boolean)
    .join(' · ')
})

const needsAttention = computed(() =>
  props.trace?.steps.some((step) => step.corrected || step.tools.some((tool) => !tool.ok)),
)

function formatDuration(ms: number) {
  return ms < 1000 ? `${ms} ms` : `${formatNumber(Math.round(ms / 100) / 10)} s`
}

/** O que distingue uma chamada da outra na lista, ex.: o título buscado. */
function subject(json: string): string {
  try {
    const { title, query, content } = JSON.parse(json)
    return String(title ?? query ?? content ?? '')
  } catch {
    return ''
  }
}

function pretty(json: string) {
  try {
    return JSON.stringify(JSON.parse(json), null, 2)
  } catch {
    // Resultado longo chega cortado, e o modelo pode mandar JSON inválido: mostra como veio.
    return json
  }
}
</script>

<template>
  <p v-if="!trace" class="trace empty">Sem registro: resposta anterior ao modo dev.</p>
  <details v-else class="trace">
    <summary>
      <ChevronRight class="chevron" aria-hidden="true" />
      <span>{{ summary }}</span>
      <TriangleAlert v-if="needsAttention" class="warn" aria-label="Teve erro ou correção" />
    </summary>

    <p class="model">{{ trace.model }}</p>
    <ol>
      <li v-for="(step, index) in trace.steps" :key="index">
        <p class="step">
          Passo {{ index + 1 }}
          <span>
            {{ formatDuration(step.duration_ms) }} ·
            {{ step.input_tokens.toLocaleString('pt-BR') }} tokens de entrada,
            {{ step.output_tokens.toLocaleString('pt-BR') }} de saída
          </span>
        </p>

        <p v-if="step.corrected" class="note">
          <TriangleAlert class="warn" aria-hidden="true" />
          Falou em cartões sem criar nenhum. A API pediu para corrigir.
        </p>
        <p v-else-if="!step.tools.length" class="note">Escreveu a resposta.</p>

        <details v-for="(tool, position) in step.tools" :key="position" class="tool">
          <summary>
            <Check v-if="tool.ok" class="ok" aria-label="Deu certo" />
            <X v-else class="bad" aria-label="Erro" />
            <code>{{ tool.name }}</code>
            <span class="subject">{{ subject(tool.arguments) }}</span>
            <span class="duration">{{ formatDuration(tool.duration_ms) }}</span>
          </summary>
          <p class="caption">Enviou</p>
          <pre tabindex="0">{{ pretty(tool.arguments) }}</pre>
          <p class="caption">Recebeu</p>
          <pre tabindex="0">{{ pretty(tool.result) }}</pre>
        </details>
      </li>
    </ol>
  </details>
</template>

<style scoped>
.trace {
  min-width: 0;
  color: var(--text-muted);
  font-size: 0.875rem;
}

summary {
  display: flex;
  align-items: center;
  gap: 8px;
  min-height: 36px;
  cursor: pointer;
  list-style: none;
}

summary::-webkit-details-marker {
  display: none;
}

summary:hover {
  color: var(--text);
}

svg {
  flex: none;
  width: 16px;
  height: 16px;
}

.trace[open] > summary .chevron {
  rotate: 90deg;
}

.warn {
  color: #f5c65b;
}

.ok {
  color: var(--accent);
}

.bad {
  color: var(--danger);
}

.model {
  margin-bottom: 12px;
}

ol {
  display: grid;
  gap: 16px;
  padding: 16px;
  border: 1px solid var(--line);
  border-radius: var(--radius);
  list-style: none;
}

li {
  min-width: 0;
}

.step {
  color: var(--text);
  font-weight: 600;
}

.step span {
  margin-left: 6px;
  color: var(--text-muted);
  font-weight: 400;
}

.note {
  display: flex;
  align-items: center;
  gap: 8px;
  margin-top: 4px;
}

.tool code {
  color: var(--text);
}

.subject {
  overflow: hidden;
  min-width: 0;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.duration {
  flex: none;
  margin-left: auto;
}

.caption {
  margin-block: 4px;
}

pre {
  max-height: 260px;
  padding: 12px;
  overflow: auto;
  border-radius: var(--radius);
  background: var(--surface);
  color: var(--text);
  font-size: 0.8125rem;
  line-height: 1.5;
  overflow-wrap: anywhere;
  white-space: pre-wrap;
}
</style>
