import { computed, reactive, ref } from 'vue'
import type { Direction } from './verdicts'

const THRESHOLD_PX = 110
/** Abaixo disto é um toque tremido, por mais rápido que seja. */
const MIN_DISTANCE_PX = 36
/** Quanto do movimento continua depois de soltar: é o que faz um peteleco curto valer. */
const FLICK_MS = 200
const VELOCITY_WINDOW_MS = 100
const FRAME_MS = 16

interface Point {
  x: number
  y: number
}

const distance = ({ x, y }: Point) => Math.hypot(x, y)

function directionOf({ x, y }: Point): Direction | null {
  if (-y > Math.abs(x)) return 'up'
  if (Math.abs(x) <= y || x === 0) return null
  return x > 0 ? 'right' : 'left'
}

/** Arrastar com Pointer Events. Soltar longe, ou com velocidade, confirma a direção. */
export function useSwipe(onSwipe: (direction: Direction) => void) {
  const offset = reactive<Point>({ x: 0, y: 0 })
  const dragging = ref(false)
  let pointerId: number | null = null
  let start: Point = { x: 0, y: 0 }
  let samples: (Point & { time: number })[] = []

  const direction = computed(() => (dragging.value ? directionOf(offset) : null))
  const strength = computed(() =>
    direction.value ? Math.min(1, distance(offset) / THRESHOLD_PX) : 0,
  )

  function track(event: PointerEvent) {
    offset.x = event.clientX - start.x
    offset.y = event.clientY - start.y
    samples = samples.filter(({ time }) => event.timeStamp - time <= VELOCITY_WINDOW_MS)
    samples.push({ ...offset, time: event.timeStamp })
  }

  function projected(): Point {
    const first = samples[0]!
    const last = samples.at(-1)!
    const factor = FLICK_MS / Math.max(FRAME_MS, last.time - first.time)
    return { x: last.x + (last.x - first.x) * factor, y: last.y + (last.y - first.y) * factor }
  }

  function onPointerdown(event: PointerEvent) {
    if (pointerId !== null || event.button !== 0) return
    const card = event.currentTarget as HTMLElement
    card.setPointerCapture(event.pointerId)
    pointerId = event.pointerId
    start = { x: event.clientX, y: event.clientY }
    samples = []
    dragging.value = true
    track(event)
  }

  function onPointermove(event: PointerEvent) {
    if (event.pointerId === pointerId) track(event)
  }

  function onPointerup(event: PointerEvent) {
    if (event.pointerId !== pointerId) return
    track(event)
    const chosen = direction.value
    const target = projected()
    const isFarEnough = distance(offset) >= MIN_DISTANCE_PX && distance(target) >= THRESHOLD_PX
    if (chosen && isFarEnough && directionOf(target) === chosen) {
      // O cartão fica onde foi solto: a animação de saída continua dali.
      pointerId = null
      onSwipe(chosen)
    } else {
      release()
    }
  }

  function release() {
    pointerId = null
    dragging.value = false
    offset.x = 0
    offset.y = 0
  }

  const handlers = {
    pointerdown: onPointerdown,
    pointermove: onPointermove,
    pointerup: onPointerup,
    pointercancel: release,
  }

  return { offset, dragging, direction, strength, handlers }
}
