import { afterEach, describe, expect, it } from 'vitest'

import { safeRedirect } from '@/features/auth/setup'
import { jsonResponse, makeUser, mockApi, mountApp } from '@/test/utils'

const emptyPage = { items: [], total: 0, limit: 50, offset: 0 }

afterEach(() => {
  document.body.innerHTML = ''
})

describe('route guard', () => {
  it('sends anonymous visitors to login and remembers the target', async () => {
    const { router } = await mountApp('/clients')

    expect(router.currentRoute.value.name).toBe('login')
    expect(router.currentRoute.value.query.redirect).toBe('/clients')
  })

  it('keeps signed-in users away from the login page', async () => {
    const { router } = await mountApp('/login', { user: makeUser() })

    expect(router.currentRoute.value.name).toBe('sources')
  })

  it('forces a temporary password to be changed first', async () => {
    const { router } = await mountApp('/clients', {
      user: makeUser({ must_change_password: true }),
    })

    expect(router.currentRoute.value.name).toBe('change-password')
  })

  it('hides admin pages from regular users', async () => {
    const { router } = await mountApp('/users', { user: makeUser({ role: 'user' }) })

    expect(router.currentRoute.value.name).toBe('sources')
  })

  it('lets admins open the users page', async () => {
    mockApi({ 'GET /api/users': () => jsonResponse(emptyPage) })
    const { router } = await mountApp('/users', { user: makeUser() })

    expect(router.currentRoute.value.name).toBe('users')
  })
})

describe('safeRedirect', () => {
  it.each([
    ['/users?q=1', '/users?q=1'],
    ['//evil.example', null],
    ['https://evil.example', null],
    [undefined, null],
    [['/a'], null],
  ])('%j → %j', (value, expected) => {
    expect(safeRedirect(value)).toBe(expected)
  })
})
