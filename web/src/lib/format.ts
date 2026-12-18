const decimal = new Intl.NumberFormat('pt-BR', { maximumFractionDigits: 1 })
const points = new Intl.NumberFormat('pt-BR', {
  maximumFractionDigits: 1,
  signDisplay: 'exceptZero',
})
const date = new Intl.DateTimeFormat('pt-BR', { dateStyle: 'medium' })

export const formatNumber = (value: number) => decimal.format(value)
export const formatHours = (hours: number) => `${decimal.format(hours)} h`
export const formatPoints = (value: number) => points.format(value)
export const formatTokens = (count: number) => `${count.toLocaleString('pt-BR')} tokens`
export const formatDuration = (ms: number) =>
  ms < 1000 ? `${ms} ms` : `${decimal.format(ms / 1000)} s`
export const formatDate = (iso: string) => date.format(new Date(iso))

/** Indenta o JSON. Texto cortado ou inválido sai como veio. */
export function formatJson(text: string): string {
  try {
    return JSON.stringify(JSON.parse(text), null, 2)
  } catch {
    return text
  }
}

/** Para buscar e comparar sem depender de acento ou caixa. */
export const normalize = (text: string) =>
  text
    .normalize('NFD')
    .replace(/\p{Diacritic}/gu, '')
    .toLowerCase()
    .trim()
