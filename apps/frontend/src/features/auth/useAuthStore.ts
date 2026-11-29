import { defineStore } from 'pinia'
import { computed, ref } from 'vue'

import type { AuthResponse, User } from '@/api/types'
import { authApi } from '@/features/auth/api'

/**
 * Session state. The access token lives only in memory; the refresh token is an
 * httpOnly cookie the browser sends to /api/auth, so a page reload restores the
 * session through `restore()`.
 */
const REFRESH_LOCK = 'pm:auth-refresh'

/** Runs `task` while holding a lock shared by all tabs, where the browser supports it. */
async function acrossTabs<T>(name: string, task: () => Promise<T>): Promise<T> {
  const locks = typeof navigator === 'undefined' ? undefined : navigator.locks
  return locks ? await locks.request(name, task) : task()
}

export const useAuthStore = defineStore('auth', () => {
  const user = ref<User | null>(null)
  const accessToken = ref<string | null>(null)
  /** True once we know whether a session exists (after the first restore). */
  const initialized = ref(false)

  const isAuthenticated = computed(() => user.value !== null)
  const isAdmin = computed(() => user.value?.role === 'admin')
  const mustChangePassword = computed(() => user.value?.must_change_password ?? false)

  let pendingRefresh: Promise<boolean> | null = null

  function apply(response: AuthResponse): void {
    accessToken.value = response.access_token
    user.value = response.user
    initialized.value = true
  }

  function clear(): void {
    accessToken.value = null
    user.value = null
    initialized.value = true
  }

  async function login(login: string, password: string): Promise<void> {
    apply(await authApi.login(login, password))
  }

  /**
   * Single-flight: parallel 401s share one refresh request. Across tabs, refreshes take
   * turns: each one replaces the session cookie, so two tabs refreshing at once (e.g. when
   * a laptop wakes up) would send the same cookie and the second tab would be signed out.
   * Waiting for the lock means it sends the cookie the first tab just received.
   */
  function refresh(): Promise<boolean> {
    pendingRefresh ??= acrossTabs(REFRESH_LOCK, () => authApi.refresh())
      .then((response) => {
        apply(response)
        return true
      })
      .catch(() => {
        clear()
        return false
      })
      .finally(() => {
        pendingRefresh = null
      })
    return pendingRefresh
  }

  async function restore(): Promise<boolean> {
    if (isAuthenticated.value) return true
    if (initialized.value) return false
    return refresh()
  }

  async function logout(): Promise<void> {
    try {
      await authApi.logout()
    } finally {
      clear()
    }
  }

  async function changePassword(currentPassword: string, newPassword: string): Promise<void> {
    apply(await authApi.changePassword(currentPassword, newPassword))
  }

  function setUser(updated: User): void {
    if (user.value?.id === updated.id) user.value = updated
  }

  return {
    user,
    accessToken,
    initialized,
    isAuthenticated,
    isAdmin,
    mustChangePassword,
    login,
    refresh,
    restore,
    logout,
    changePassword,
    clear,
    setUser,
  }
})
