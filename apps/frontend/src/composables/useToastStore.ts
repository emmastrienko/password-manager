import { defineStore } from 'pinia'
import { ref } from 'vue'

export type ToastTone = 'success' | 'error'

/** A button inside the toast, e.g. "Скасувати" to undo what was just done. */
export interface ToastAction {
  label: string
  run: () => void
}

export interface Toast {
  id: number
  message: string
  tone: ToastTone
  action?: ToastAction
}

export interface ToastOptions {
  action?: ToastAction
  durationMs?: number
}

const TOAST_DURATION_MS = 4_000

export const useToastStore = defineStore('toast', () => {
  const toasts = ref<Toast[]>([])
  let nextId = 1

  function dismiss(id: number): void {
    toasts.value = toasts.value.filter((toast) => toast.id !== id)
  }

  /** Returns the toast's id, so the caller can close it early. */
  function show(message: string, tone: ToastTone, options: ToastOptions = {}): number {
    const id = nextId++
    toasts.value.push({ id, message, tone, action: options.action })
    setTimeout(() => dismiss(id), options.durationMs ?? TOAST_DURATION_MS)
    return id
  }

  /** Runs the toast's action once and closes it. */
  function runAction(toast: Toast): void {
    dismiss(toast.id)
    toast.action?.run()
  }

  return {
    toasts,
    dismiss,
    runAction,
    success: (message: string, options?: ToastOptions) => show(message, 'success', options),
    error: (message: string, options?: ToastOptions) => show(message, 'error', options),
  }
})
