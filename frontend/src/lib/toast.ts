/** A tiny toast list outside React, so any code (such as the query client) can show one. */

export type Toast = { id: number; text: string }

let toasts: Toast[] = []
let nextId = 1
const listeners = new Set<() => void>()

const emit = () => listeners.forEach((listener) => listener())

export function subscribeToasts(listener: () => void) {
  listeners.add(listener)

  return () => {
    listeners.delete(listener)
  }
}

export function getToasts() {
  return toasts
}

export function dismissToast(id: number) {
  toasts = toasts.filter((toast) => toast.id !== id)
  emit()
}

/** Show a message for a few seconds. */
export function showToast(text: string, ms = 3500) {
  const id = nextId++
  toasts = [...toasts, { id, text }].slice(-4)
  emit()
  window.setTimeout(() => dismissToast(id), ms)
}
