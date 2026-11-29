import { onBeforeUnmount } from 'vue'

export const CLIPBOARD_CLEAR_MS = 30_000

/**
 * Copies a secret and wipes the clipboard after 30 s, unless the user has copied
 * something else in the meantime.
 */
export function useClipboard() {
  let timer: ReturnType<typeof setTimeout> | undefined

  async function clearIfUnchanged(value: string): Promise<void> {
    try {
      if ((await navigator.clipboard.readText()) !== value) return
    } catch {
      // Reading may be denied; clearing is still the safer default for a secret.
    }
    await navigator.clipboard.writeText('').catch(() => undefined)
  }

  async function copySecret(value: string): Promise<void> {
    await navigator.clipboard.writeText(value)
    clearTimeout(timer)
    timer = setTimeout(() => void clearIfUnchanged(value), CLIPBOARD_CLEAR_MS)
  }

  onBeforeUnmount(() => clearTimeout(timer))

  return { copySecret }
}
