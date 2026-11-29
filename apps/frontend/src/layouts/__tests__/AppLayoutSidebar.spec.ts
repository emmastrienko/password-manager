import { flushPromises } from '@vue/test-utils'
import { afterEach, describe, expect, it, vi } from 'vitest'

import { emptySources, makeUser, mockApi, mountApp } from '@/test/utils'

afterEach(() => {
  document.body.innerHTML = ''
})

const navLabels = (wrapper: Awaited<ReturnType<typeof mountApp>>['wrapper']) =>
  wrapper.findAll('nav a').map((link) => link.text())

describe('AppLayoutSidebar', () => {
  it('shows all sections to admins, in Ukrainian', async () => {
    const { wrapper } = await mountApp('/sources', { user: makeUser() })

    expect(navLabels(wrapper)).toEqual(['Паролі', 'Клієнти', 'Користувачі', 'Зміна паролів'])
    expect(wrapper.text()).toContain('Олена Коваль')
  })

  it('shows regular users only their passwords', async () => {
    const { wrapper } = await mountApp('/sources', { user: makeUser({ role: 'user' }) })

    expect(navLabels(wrapper)).toEqual(['Паролі'])
  })

  it('highlights the active route', async () => {
    const { wrapper } = await mountApp('/clients', { user: makeUser() })

    expect(wrapper.find('.app-layout-sidebar__link--active').text()).toBe('Клієнти')
  })

  it('signs out and returns to the login page', async () => {
    const fetchMock = mockApi({
      'GET /api/sources': emptySources,
      'POST /api/auth/logout': () => new Response(null, { status: 204 }),
    })
    const { wrapper, router, auth } = await mountApp('/sources', { user: makeUser() })

    await wrapper.find('.app-layout-sidebar__logout').trigger('click')
    await flushPromises()

    expect(fetchMock).toHaveBeenCalledWith(
      expect.stringContaining('/api/auth/logout'),
      expect.objectContaining({ method: 'POST' }),
    )
    expect(auth.user).toBeNull()
    await vi.waitFor(() => expect(router.currentRoute.value.name).toBe('login'))
  })
})
