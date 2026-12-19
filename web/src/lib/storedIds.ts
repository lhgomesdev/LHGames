export function readStoredIds(key: string): string[] {
  try {
    const ids: unknown = JSON.parse(localStorage.getItem(key) ?? '[]')
    return Array.isArray(ids) ? ids.filter((id) => typeof id === 'string') : []
  } catch {
    return []
  }
}

export const storeIds = (key: string, ids: string[]) =>
  localStorage.setItem(key, JSON.stringify(ids))
