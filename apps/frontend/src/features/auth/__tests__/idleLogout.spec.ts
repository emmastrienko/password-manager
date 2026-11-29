import { flushPromises } from '@vue/test-utils'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'

import { IDLE_TIMEOUT_MS } from '@/features/auth/useIdleLogout'
import { jsonResponse, makeUser, mockApi, mountApp, page } from '@/test/utils'

const member = makeUser({ role: 'user' })

describe('Idle logout', () => {
  beforeEach(() => {
    localStorage.clear()
    vi.useFakeTimers({ shouldAdvanceTime: true })
  })

  afterEach(() => {
    vi.useRealTimers()
  })

  function api() {
    return mockApi({
      'GET /api/me/credentials': () => page([], { source_total: 0, sources: [] }),
      'POST /api/auth/logout': () => new Response(null, { status: 204 }),
      'GET /api/auth/me': () => jsonResponse(member),
    })
  }

  it('signs out after 15 minutes without input and says why', async () => {
    const fetchMock = api()
    const { wrapper, router } = await mountApp('/sources', { user: member })

    await vi.advanceTimersByTimeAsync(IDLE_TIMEOUT_MS + 60_000)
    await flushPromises()

    // The login page is loaded lazily, so the navigation can finish a moment later.
    await vi.waitFor(() => expect(router.currentRoute.value.name).toBe('login'))
    expect(fetchMock.mock.calls.some(([url]) => String(url).endsWith('/auth/logout'))).toBe(true)
    await vi.waitFor(() => expect(wrapper.text()).toContain('Ви не працювали 15 хвилин'))
  })

  it('keeps the session while the person is working', async () => {
    api()
    const { router } = await mountApp('/sources', { user: member })

    for (let minute = 0; minute < 20; minute += 5) {
      await vi.advanceTimersByTimeAsync(5 * 60_000)
      window.dispatchEvent(new Event('keydown'))
    }
    await flushPromises()

    expect(router.currentRoute.value.name).toBe('sources')
  })
})
