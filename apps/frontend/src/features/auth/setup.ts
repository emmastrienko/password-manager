import type { RouteLocationRaw, Router } from 'vue-router'

import { configureAuth } from '@/api/http'
import { queryClient } from '@/app/query'
import { useAuthStore } from '@/features/auth/useAuthStore'

/** Only same-app paths are accepted as a post-login redirect (no open redirects). */
export function safeRedirect(value: unknown): string | null {
  return typeof value === 'string' && value.startsWith('/') && !value.startsWith('//')
    ? value
    : null
}

export function installAuth(router: Router): void {
  const auth = useAuthStore()

  configureAuth({
    getAccessToken: () => auth.accessToken,
    refresh: () => auth.refresh(),
    onSessionExpired: () => {
      auth.clear()
      queryClient.clear() // never show one user's cached data to the next
      void router.push({ name: 'login', query: { redirect: router.currentRoute.value.fullPath } })
    },
  })

  router.beforeEach(async (to): Promise<RouteLocationRaw | boolean> => {
    const signedIn = await auth.restore()

    if (to.meta.public) {
      return signedIn && to.name === 'login' ? { name: 'home' } : true
    }
    if (!signedIn) {
      return { name: 'login', query: { redirect: to.fullPath } }
    }
    if (auth.mustChangePassword && to.name !== 'change-password') {
      return { name: 'change-password' }
    }
    if (to.meta.adminOnly && !auth.isAdmin) {
      return { name: 'home' }
    }
    return true
  })
}
