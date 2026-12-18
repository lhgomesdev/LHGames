<script setup lang="ts">
import { computed } from 'vue'
import type { RecommendationTrace } from '@/api/types'
import TracePanel from '@/components/dev/TracePanel.vue'
import TraceText from '@/components/dev/TraceText.vue'
import { formatDuration, formatNumber, formatPoints, formatTokens } from '@/lib/format'

const FALLBACK_REASONS: Record<NonNullable<RecommendationTrace['fallback']>, string> = {
  not_configured: 'A IA está desligada: falta configurar o modelo ou a chave no servidor.',
  unavailable: 'A IA não respondeu: demorou demais ou o serviço falhou.',
  invalid_reply:
    'A resposta da IA não serviu: veio fora do formato ou com um jogo que não era candidato.',
}

const props = defineProps<{ trace: RecommendationTrace }>()

const summary = computed(() => {
  const { fallback, candidates, duration_ms, input_tokens, output_tokens } = props.trace
  const tokens = input_tokens + output_tokens
  return [
    fallback ? 'Escolha por regras' : 'Escolha da IA',
    `${candidates.length} candidato${candidates.length === 1 ? '' : 's'}`,
    fallback !== 'not_configured' && formatDuration(duration_ms),
    tokens > 0 && formatTokens(tokens),
  ]
    .filter(Boolean)
    .join(' · ')
})

/** O que fugiu do esperado: a IA não escolheu, ou não escolheu o primeiro da pontuação. */
const warning = computed(() => {
  const { fallback, candidates } = props.trace
  if (fallback) return FALLBACK_REASONS[fallback]
  const position = candidates.findIndex((candidate) => candidate.chosen) + 1
  return position > 1
    ? `A IA discordou da pontuação: escolheu o ${position}º da lista.`
    : undefined
})
</script>

<template>
  <TracePanel :summary="summary" :model="trace.model" :warning="warning">
    <div class="body">
      <p v-if="warning" class="warning">{{ warning }}</p>

      <table>
        <caption class="sr-only">
          Candidatos, da maior para a menor pontuação
        </caption>
        <thead>
          <tr>
            <th scope="col"><span aria-hidden="true">#</span><span class="sr-only">Posição</span></th>
            <th scope="col">Jogo e fatores</th>
            <th scope="col" class="score">Pontos</th>
          </tr>
        </thead>
        <tbody>
          <tr
            v-for="(candidate, index) in trace.candidates"
            :key="candidate.game_id"
            :class="{ chosen: candidate.chosen }"
          >
            <td>{{ index + 1 }}</td>
            <th scope="row">
              {{ candidate.title }}
              <span v-if="candidate.chosen" class="tag">Escolhido</span>
              <ul v-if="candidate.factors.length">
                <li v-for="factor in candidate.factors" :key="factor.kind">
                  {{ factor.label }}
                  <b :class="{ negative: factor.points < 0 }">{{ formatPoints(factor.points) }}</b>
                </li>
              </ul>
              <p v-else>Nenhum fator pesou</p>
            </th>
            <td class="score">{{ formatNumber(candidate.score) }}</td>
          </tr>
        </tbody>
      </table>

      <TraceText
        v-if="trace.reply !== null"
        caption="Resposta da IA"
        :text="trace.reply || '(vazia)'"
      />
    </div>
  </TracePanel>
</template>

<style scoped>
.body {
  display: grid;
  gap: 12px;
  padding: 16px;
  border: 1px solid var(--line);
  border-radius: var(--radius);
  background: rgb(var(--bg-rgb) / 0.8);
}

.body > * {
  min-width: 0;
}

.warning {
  color: var(--warning);
}

table {
  width: 100%;
  border-collapse: collapse;
  font-variant-numeric: tabular-nums;
}

th,
td {
  padding: 8px;
  border-bottom: 1px solid var(--line);
  font-weight: 400;
  text-align: left;
  vertical-align: top;
}

tbody th {
  width: 100%;
  color: var(--text);
  font-weight: 600;
  overflow-wrap: anywhere;
}

.score {
  text-align: right;
}

tbody .score {
  color: var(--text);
  font-weight: 600;
}

.chosen {
  background: var(--surface-raised);
  box-shadow: inset 3px 0 var(--accent);
}

.tag {
  margin-left: 6px;
  color: var(--accent);
  font-size: 0.8125rem;
}

tbody ul {
  display: flex;
  flex-wrap: wrap;
  gap: 2px 14px;
}

tbody li,
tbody p {
  margin-top: 2px;
  color: var(--text-muted);
  font-size: 0.8125rem;
  font-weight: 400;
}

b {
  color: var(--accent);
  font-weight: 600;
}

.negative {
  color: var(--danger);
}
</style>
