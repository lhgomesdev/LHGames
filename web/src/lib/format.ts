const decimal = new Intl.NumberFormat('pt-BR', { maximumFractionDigits: 1 })
const date = new Intl.DateTimeFormat('pt-BR', { dateStyle: 'medium' })

export const formatNumber = (value: number) => decimal.format(value)
export const formatHours = (hours: number) => `${decimal.format(hours)} h`
export const formatDate = (iso: string) => date.format(new Date(iso))

/** Para buscar e comparar sem depender de acento ou caixa. */
export const normalize = (text: string) =>
  text
    .normalize('NFD')
    .replace(/\p{Diacritic}/gu, '')
    .toLowerCase()
    .trim()
