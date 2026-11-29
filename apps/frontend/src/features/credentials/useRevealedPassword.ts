import { onBeforeUnmount, ref } from 'vue'

import { useClipboard } from '@/composables/useClipboard'
import { credentialsApi } from '@/features/credentials/api'

export const REVEAL_TIMEOUT_MS = 30_000

/**
 * Shows or copies one credential's password on demand. The decrypted value is kept
 * only while it is visible and is wiped after 30 s, on hide and on unmount.
 */
export function useRevealedPassword(credentialId: () => string) {
  return useRevealedSecret(async () => (await credentialsApi.reveal(credentialId())).password)
}

/** The same show/copy/wipe behaviour for any secret, e.g. a pending new password. */
export function useRevealedSecret(load: () => Promise<string>) {
  const password = ref<string | null>(null)
  const pending = ref(false)
  const { copySecret } = useClipboard()
  let timer: ReturnType<typeof setTimeout> | undefined

  function hide(): void {
    clearTimeout(timer)
    password.value = null
  }

  async function fetchPassword(): Promise<string> {
    pending.value = true
    try {
      return await load()
    } finally {
      pending.value = false
    }
  }

  async function show(): Promise<void> {
    password.value = await fetchPassword()
    clearTimeout(timer)
    timer = setTimeout(hide, REVEAL_TIMEOUT_MS)
  }

  async function toggle(): Promise<void> {
    if (password.value === null) await show()
    else hide()
  }

  /** Copies without showing; the clipboard is cleared after 30 s as well. */
  async function copy(): Promise<void> {
    await copySecret(password.value ?? (await fetchPassword()))
  }

  onBeforeUnmount(hide)

  return { password, pending, toggle, copy, hide }
}
