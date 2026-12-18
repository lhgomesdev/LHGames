import { ref } from 'vue'

const DURATION_MS = 6_000

export interface Toast {
  id: number
  message: string
  kind: 'info' | 'error'
  action?: { label: string; run: () => void }
}

const toasts = ref<Toast[]>([])
let nextId = 0

function dismissToast(id: number) {
  toasts.value = toasts.value.filter((toast) => toast.id !== id)
}

function push(toast: Omit<Toast, 'id'>) {
  const id = nextId++
  toasts.value = [...toasts.value.slice(-2), { ...toast, id }]
  setTimeout(() => dismissToast(id), DURATION_MS)
}

export function useToasts() {
  return {
    toasts,
    dismissToast,
    notify: (message: string, action?: Toast['action']) => push({ message, action, kind: 'info' }),
    notifyError: (message: string) => push({ message, kind: 'error' }),
  }
}
