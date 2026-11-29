import { flushPromises } from '@vue/test-utils'
import { afterEach, describe, expect, it, vi } from 'vitest'

import { jsonResponse, makeUser, mockApi, mountApp, requestUrl } from '@/test/utils'

const admin = makeUser()
const employee = makeUser({
  id: '00000000-0000-7000-8000-000000000002',
  login: 'ivan.petrenko',
  full_name: 'Іван Петренко',
  phone: '+380501112233',
  role: 'user',
  status: 'blocked',
})

afterEach(() => {
  vi.useRealTimers()
  document.body.innerHTML = ''
})

describe('UserListPage', () => {
  it('lists users with their status and the total', async () => {
    mockApi({
      'GET /api/users': () =>
        jsonResponse({ items: [admin, employee], total: 2, limit: 50, offset: 0 }),
    })
    const { wrapper } = await mountApp('/users', { user: admin })

    const rows = wrapper.findAll('tbody tr')
    expect(rows).toHaveLength(2)
    expect(rows[1]!.text()).toContain('Іван Петренко')
    expect(rows[1]!.text()).toContain('+380501112233')
    expect(rows[1]!.text()).toContain('Заблокований')
    expect(wrapper.find('.base-stat-card__value').text()).toBe('2')
  })

  it('sends the URL filters to the API', async () => {
    const fetchMock = mockApi({
      'GET /api/users': () => jsonResponse({ items: [], total: 0, limit: 50, offset: 0 }),
    })
    const { wrapper } = await mountApp('/users?q=іван&status=blocked', { user: admin })

    const url = requestUrl(fetchMock, '/api/users')
    expect(url.searchParams.get('q')).toBe('іван')
    expect(url.searchParams.get('status')).toBe('blocked')
    expect(wrapper.text()).toContain('Нічого не знайдено')
    expect(wrapper.text()).toContain('Скинути фільтр')
  })

  it('writes the search to the URL after typing stops', async () => {
    mockApi({
      'GET /api/users': () => jsonResponse({ items: [], total: 0, limit: 50, offset: 0 }),
    })
    const { wrapper, router } = await mountApp('/users?offset=50', { user: admin })

    await wrapper.find('input[type="search"]').setValue('петренко')
    await new Promise((resolve) => setTimeout(resolve, 350))
    await flushPromises()

    expect(router.currentRoute.value.query).toEqual({ q: 'петренко' }) // back to page one
  })

  it('shows the empty state when there are no users', async () => {
    mockApi({
      'GET /api/users': () => jsonResponse({ items: [], total: 0, limit: 50, offset: 0 }),
    })
    const { wrapper } = await mountApp('/users', { user: admin })

    expect(wrapper.text()).toContain('Користувачів поки немає')
  })
})
