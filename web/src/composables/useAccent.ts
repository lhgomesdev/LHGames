import { onUnmounted } from 'vue'

/** Troca a cor de destaque do app enquanto a tela estiver aberta. */
export function useAccent() {
  const { style } = document.documentElement
  onUnmounted(() => style.removeProperty('--accent'))
  return { setAccent: (color: string) => style.setProperty('--accent', color) }
}
