import { useQueryClient } from '@tanstack/vue-query'
import { onBeforeUnmount, onMounted } from 'vue'
import { useRouter } from 'vue-router'

import { useAuthStore } from '@/features/auth/useAuthStore'

export const IDLE_TIMEOUT_MS = 15 * 60 * 1000

const ACTIVITY_EVENTS = ['pointerdown', 'keydown', 'wheel', 'touchstart'] as const
// Shared by all tabs, so working in one tab keeps the others signed in.
const STORAGE_KEY = 'pm:last-activity'
const CHECK_INTERVAL_MS = 30 * 1000

function readLastActivity(): number {
  try {
    return Number(localStorage.getItem(STORAGE_KEY)) || 0
  } catch {
    return 0 // storage blocked (private mode): fall back to this tab's own timer
  }
}

/**
 * Signs the person out after 15 minutes without keyboard, mouse or touch input
 * (PLAN.md §7), so an unattended screen does not stay open on the passwords.
 */
export function useIdleLogout(timeoutMs = IDLE_TIMEOUT_MS): void {
  const auth = useAuthStore()
  const router = useRouter()
  const queryClient = useQueryClient()

  let lastActivity = Date.now()
  let timer: ReturnType<typeof setInterval> | undefined

  function markActive(): void {
    lastActivity = Date.now()
    try {
      localStorage.setItem(STORAGE_KEY, String(lastActivity))
    } catch {
      // see readLastActivity
    }
  }

  async function check(): Promise<void> {
    const idleFor = Date.now() - Math.max(lastActivity, readLastActivity())
    if (idleFor < timeoutMs || !auth.isAuthenticated) return
    await auth.logout().catch(() => undefined) // signed out locally even if offline
    queryClient.clear()
    await router.replace({ name: 'login', query: { reason: 'idle' } })
  }

  onMounted(() => {
    markActive()
    for (const event of ACTIVITY_EVENTS) {
      window.addEventListener(event, markActive, { passive: true })
    }
    timer = setInterval(() => void check(), Math.min(CHECK_INTERVAL_MS, timeoutMs))
  })

  onBeforeUnmount(() => {
    for (const event of ACTIVITY_EVENTS) window.removeEventListener(event, markActive)
    clearInterval(timer)
  })
}
