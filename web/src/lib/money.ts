// Dinheiro é sempre um inteiro em centavos. A divisão por 100 só acontece para mostrar na tela.

const MAX_CENTS = 100_000_000 // o mesmo limite da API

const currency = new Intl.NumberFormat('pt-BR', { style: 'currency', currency: 'BRL' })
const compactCurrency = new Intl.NumberFormat('pt-BR', {
  style: 'currency',
  currency: 'BRL',
  notation: 'compact',
  minimumFractionDigits: 0,
  maximumFractionDigits: 1,
})
const plain = new Intl.NumberFormat('pt-BR', { minimumFractionDigits: 2 })

export const MONEY_ERROR = 'Digite um valor de até R$ 1 milhão, como 59,90.'

export const formatMoney = (cents: number) => currency.format(cents / 100)
export const formatCompactMoney = (cents: number) => compactCurrency.format(cents / 100)
/** Sem o "R$", para preencher o campo na edição. */
export const formatMoneyInput = (cents: number) => plain.format(cents / 100)

export function formatCostPerHour(centsPerHour: number): string {
  const value = formatMoney(Math.max(1, centsPerHour))
  return `${centsPerHour < 1 ? 'menos de ' : ''}${value} por hora`
}

// Ponto seguido de três dígitos separa milhar: "1.234" são mil reais, não R$ 1,23.
const WITH_THOUSANDS = /^([1-9]\d{0,2}(?:\.\d{3})+)(?:,(\d{0,2}))?$/
const WITHOUT_THOUSANDS = /^(\d+)(?:[.,](\d{0,2}))?$/

/** Lê "59,90", "59.90", "1.234,56" ou "R$ 60" em centavos. Devolve null se não entender. */
export function parseMoney(text: string): number | null {
  const value = text.replace(/^\s*R\$/i, '').replace(/\s/g, '')
  const match = WITH_THOUSANDS.exec(value) ?? WITHOUT_THOUSANDS.exec(value)
  if (!match) return null
  const [, reais = '', fraction = ''] = match
  const cents = Number(reais.replaceAll('.', '') + fraction.padEnd(2, '0'))
  return cents <= MAX_CENTS ? cents : null
}
