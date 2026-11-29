import { afterEach, describe, expect, it, vi } from 'vitest'

import { ApiError, configureAuth, request } from '@/api/http'
import { jsonResponse } from '@/test/utils'

function stubFetch(...responses: Response[]) {
  const fetchMock = vi.fn<typeof fetch>()
  for (const response of responses) fetchMock.mockResolvedValueOnce(response)
  vi.stubGlobal('fetch', fetchMock)
  return fetchMock
}

const headersOf = (call: Parameters<typeof fetch>) => call[1]?.headers as Record<string, string>

afterEach(() => configureAuth(null))

describe('request', () => {
  it('sends the access token, the CSRF header and a JSON body', async () => {
    const fetchMock = stubFetch(jsonResponse({ ok: true }))
    configureAuth({ getAccessToken: () => 'abc', refresh: vi.fn(), onSessionExpired: vi.fn() })

    await request('/users', { method: 'POST', body: { a: 1 }, query: { q: 'x', status: '' } })

    const [url, init] = fetchMock.mock.calls[0]!
    expect(url).toBe('/api/users?q=x')
    expect(headersOf(fetchMock.mock.calls[0]!)).toMatchObject({
      Authorization: 'Bearer abc',
      'X-Requested-With': 'fetch',
      'Content-Type': 'application/json',
    })
    expect(init?.body).toBe('{"a":1}')
  })

  it('refreshes once on 401 and retries with the new token', async () => {
    let token = 'old'
    const fetchMock = stubFetch(jsonResponse({ code: 'invalid_token' }, 401), jsonResponse([1]))
    const refresh = vi.fn(async () => {
      token = 'new'
      return true
    })
    configureAuth({ getAccessToken: () => token, refresh, onSessionExpired: vi.fn() })

    await expect(request('/users')).resolves.toEqual([1])

    expect(refresh).toHaveBeenCalledOnce()
    expect(headersOf(fetchMock.mock.calls[1]!).Authorization).toBe('Bearer new')
  })

  it('reports an expired session when the refresh fails', async () => {
    stubFetch(jsonResponse({ code: 'invalid_token', message: '' }, 401))
    const onSessionExpired = vi.fn()
    configureAuth({ getAccessToken: () => null, refresh: async () => false, onSessionExpired })

    await expect(request('/users')).rejects.toMatchObject({ status: 401, code: 'invalid_token' })
    expect(onSessionExpired).toHaveBeenCalledOnce()
  })

  it('does not refresh for auth endpoints', async () => {
    stubFetch(jsonResponse({ code: 'invalid_credentials', message: '' }, 401))
    const refresh = vi.fn()
    configureAuth({ getAccessToken: () => null, refresh, onSessionExpired: vi.fn() })

    await expect(request('/auth/login', { skipAuthRefresh: true })).rejects.toBeInstanceOf(ApiError)
    expect(refresh).not.toHaveBeenCalled()
  })

  it('maps FastAPI validation errors and non-JSON failures', async () => {
    stubFetch(
      jsonResponse({ detail: [{ loc: ['body'] }] }, 422),
      new Response('Bad gateway', { status: 502 }),
    )

    await expect(request('/x')).rejects.toMatchObject({ code: 'validation_error' })
    await expect(request('/x')).rejects.toMatchObject({ status: 502, code: 'unknown_error' })
  })

  it('uses a field validator error type as the code', async () => {
    stubFetch(jsonResponse({ detail: [{ type: 'password_too_weak', loc: ['body'] }] }, 422))

    await expect(request('/x')).rejects.toMatchObject({ status: 422, code: 'password_too_weak' })
  })

  it('returns undefined for 204 responses', async () => {
    stubFetch(new Response(null, { status: 204 }))

    await expect(request('/x', { method: 'DELETE' })).resolves.toBeUndefined()
  })
})
