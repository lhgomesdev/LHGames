const decimal = new Intl.NumberFormat('pt-BR', { maximumFractionDigits: 1 })
const points = new Intl.NumberFormat('pt-BR', {
  maximumFractionDigits: 1,
  signDisplay: 'exceptZero',
})
const date = new Intl.DateTimeFormat('pt-BR', { dateStyle: 'medium' })
const month = new Intl.DateTimeFormat('pt-BR', { month: 'long', year: 'numeric' })
const shortMonth = new Intl.DateTimeFormat('pt-BR', { month: 'short' })

export const formatNumber = (value: number) => decimal.format(value)
export const formatHours = (hours: number) => `${decimal.format(hours)} h`
export const formatPoints = (value: number) => points.format(value)
export const formatTokens = (count: number) => `${count.toLocaleString('pt-BR')} tokens`
export const formatDuration = (ms: number) =>
  ms < 1000 ? `${ms} ms` : `${decimal.format(ms / 1000)} s`
export const formatDate = (iso: string) => date.format(new Date(iso))


// Sem o horário, o JavaScript leria "AAAA-MM-DD" em UTC, que no Brasil é o dia anterior.
const localDate = (day: string) => new Date(`${day}T00:00`)
export const formatDay = (day: string) => date.format(localDate(day))
export const formatMonth = (yearMonth: string) => month.format(localDate(`${yearMonth}-01`))
export const formatShortMonth = (yearMonth: string) =>
  shortMonth.format(localDate(`${yearMonth}-01`)).replace('.', '')

/** Hoje no fuso do usuário, como AAAA-MM-DD. */
export function today(): string {
  const now = new Date()
  const pad = (value: number) => String(value).padStart(2, '0')
  return `${now.getFullYear()}-${pad(now.getMonth() + 1)}-${pad(now.getDate())}`
}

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
