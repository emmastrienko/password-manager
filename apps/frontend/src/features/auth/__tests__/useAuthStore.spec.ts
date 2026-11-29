import { createPinia, setActivePinia } from 'pinia'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'

import { useAuthStore } from '@/features/auth/useAuthStore'
import { jsonResponse, makeUser, mockApi } from '@/test/utils'

const session = (user = makeUser()) => ({ access_token: 'token', expires_in: 600, user })

beforeEach(() => setActivePinia(createPinia()))
afterEach(() => vi.unstubAllGlobals())

/** Web Locks as browsers implement them: callbacks for one name run one after another. */
function fakeLocks() {
  const tails = new Map<string, Promise<unknown>>()
  return {
    request<T>(name: string, task: () => Promise<T>): Promise<T> {
      const run = (tails.get(name) ?? Promise.resolve()).then(task)
      tails.set(name, run.catch(() => undefined))
      return run
    },
  }
}

/**
 * A server that rotates the refresh cookie and rejects one that was already used, like
 * the real one. The cookie a request carries is the one current when it was sent.
 */
function rotatingServer() {
  let cookie = 1
  return mockApi({
    'POST /api/auth/refresh': async () => {
      const sent = cookie
      await new Promise((resolve) => setTimeout(resolve, 5))
      if (sent !== cookie) return jsonResponse({ code: 'invalid_token' }, 401)
      cookie += 1
      return jsonResponse(session())
    },
  })
}

describe('useAuthStore', () => {
  it('keeps the access token in memory after login', async () => {
    mockApi({ 'POST /api/auth/login': () => jsonResponse(session()) })
    const auth = useAuthStore()

    await auth.login('admin', 'secret')

    expect(auth.accessToken).toBe('token')
    expect(auth.isAdmin).toBe(true)
  })

  it('shares one refresh request between parallel callers', async () => {
    const fetchMock = mockApi({ 'POST /api/auth/refresh': () => jsonResponse(session()) })
    const auth = useAuthStore()

    const results = await Promise.all([auth.refresh(), auth.refresh(), auth.refresh()])

    expect(results).toEqual([true, true, true])
    expect(fetchMock).toHaveBeenCalledOnce()
  })

  it('restores a session once and remembers when there is none', async () => {
    const fetchMock = mockApi({
      'POST /api/auth/refresh': () => jsonResponse({ code: 'not_authenticated' }, 401),
    })
    const auth = useAuthStore()

    expect(await auth.restore()).toBe(false)
    expect(await auth.restore()).toBe(false)
    expect(fetchMock).toHaveBeenCalledOnce()
    expect(auth.initialized).toBe(true)
  })

  it('clears the session on logout even if the request fails', async () => {
    mockApi({
      'POST /api/auth/login': () => jsonResponse(session()),
      'POST /api/auth/logout': () => jsonResponse({ code: 'unknown_error' }, 500),
    })
    const auth = useAuthStore()
    await auth.login('admin', 'secret')

    await expect(auth.logout()).rejects.toThrow()

    expect(auth.user).toBeNull()
    expect(auth.accessToken).toBeNull()
  })

  it('flags users who must change a temporary password', async () => {
    mockApi({
      'POST /api/auth/login': () => jsonResponse(session(makeUser({ must_change_password: true }))),
    })
    const auth = useAuthStore()

    await auth.login('new.user', 'temporary')

    expect(auth.mustChangePassword).toBe(true)
  })

  it('lets tabs take turns refreshing, so the second one is not signed out', async () => {
    vi.stubGlobal('navigator', { ...navigator, locks: fakeLocks() })
    rotatingServer()
    const firstTab = useAuthStore()
    setActivePinia(createPinia())
    const secondTab = useAuthStore()

    const results = await Promise.all([firstTab.refresh(), secondTab.refresh()])

    expect(results).toEqual([true, true])
  })

  it('shows why the lock is needed: without it the second tab is signed out', async () => {
    vi.stubGlobal('navigator', { ...navigator, locks: undefined })
    rotatingServer()
    const firstTab = useAuthStore()
    setActivePinia(createPinia())
    const secondTab = useAuthStore()

    const results = await Promise.all([firstTab.refresh(), secondTab.refresh()])

    expect(results).toEqual([true, false])
  })
})
