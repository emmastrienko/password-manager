import { flushPromises } from '@vue/test-utils'
import { afterEach, describe, expect, it, vi } from 'vitest'

import { emptySources, jsonResponse, makeUser, mockApi, mountApp } from '@/test/utils'

afterEach(() => {
  document.body.innerHTML = ''
})

async function submitLogin(wrapper: Awaited<ReturnType<typeof mountApp>>['wrapper']) {
  const [login, password] = wrapper.findAll('input')
  await login!.setValue('Admin')
  await password!.setValue('secret')
  await wrapper.find('form').trigger('submit')
  await flushPromises()
}

describe('LoginPage', () => {
  it('signs in and returns to the requested page', async () => {
    const fetchMock = mockApi({
      'POST /api/auth/login': () =>
        jsonResponse({ access_token: 't', expires_in: 600, user: makeUser() }),
      'GET /api/clients': () =>
        jsonResponse({ items: [], total: 0, limit: 50, offset: 0, credential_total: 0 }),
    })
    const { wrapper, router } = await mountApp('/login?redirect=/clients')

    await submitLogin(wrapper)

    expect(JSON.parse(String(fetchMock.mock.calls[0]![1]!.body))).toEqual({
      login: 'Admin',
      password: 'secret',
    })
    // The first visit compiles the lazy clients page, which can take over a second.
    await vi.waitFor(() => expect(router.currentRoute.value.fullPath).toBe('/clients'), {
      timeout: 5000,
    })
  })

  it('shows a Ukrainian error and clears the password on failure', async () => {
    mockApi({
      'POST /api/auth/login': () =>
        jsonResponse({ code: 'invalid_credentials', message: 'Invalid' }, 401),
    })
    const { wrapper, router } = await mountApp('/login')

    await submitLogin(wrapper)

    expect(wrapper.find('[role="alert"]').text()).toBe('Невірний логін або пароль')
    expect(wrapper.findAll('input')[1]!.element.value).toBe('')
    expect(router.currentRoute.value.name).toBe('login')
  })

  it('ignores an external redirect target', async () => {
    mockApi({
      'POST /api/auth/login': () =>
        jsonResponse({ access_token: 't', expires_in: 600, user: makeUser() }),
      'GET /api/sources': emptySources,
    })
    const { wrapper, router } = await mountApp('/login?redirect=//evil.example')

    await submitLogin(wrapper)

    // The first visit compiles the lazy sources page, which can take over a second.
    await vi.waitFor(() => expect(router.currentRoute.value.name).toBe('sources'), { timeout: 5000 })
  })
})
