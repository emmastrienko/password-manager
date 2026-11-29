import { flushPromises } from '@vue/test-utils'
import { afterEach, describe, expect, it, vi } from 'vitest'

import type { UserAccess } from '@/api/types'
import {
  CLIENT_ID,
  CREDENTIAL_ID,
  jsonResponse,
  makeClient,
  makeCredential,
  makeUser,
  mockApi,
  mountApp,
  page,
  SOURCE_ID,
} from '@/test/utils'

const employee = makeUser({
  id: '00000000-0000-7000-8000-000000000002',
  login: 'ivan.petrenko',
  full_name: 'Іван Петренко',
  role: 'user',
})
const client = makeClient()

afterEach(() => {
  document.body.innerHTML = ''
})

const dialogButton = (text: string) =>
  [...document.body.querySelectorAll<HTMLButtonElement>('[role="dialog"] button')].find(
    (button) => button.textContent?.trim().startsWith(text),
  )

describe('Regular user: my passwords', () => {
  it('lists granted passwords read-only, with the source and its filter', async () => {
    const fetchMock = mockApi({
      'GET /api/me/credentials': () =>
        page([makeCredential({ client: { id: CLIENT_ID, full_name: client.full_name } })], {
          source_total: 1,
          sources: [{ id: SOURCE_ID, name: 'Google Workspace', has_logo: false }],
        }),
      [`POST /api/credentials/${CREDENTIAL_ID}/reveal`]: () =>
        jsonResponse({ password: 'Xk9#mQ2!vR7p', comment: null }),
    })
    const { wrapper } = await mountApp('/sources?source=' + SOURCE_ID, { user: employee })
    await vi.waitFor(() => expect(wrapper.find('tbody tr').exists()).toBe(true))

    const url = new URL(String(fetchMock.mock.calls[0]![0]), 'http://localhost')
    expect(url.searchParams.get('source_id')).toBe(SOURCE_ID)
    const row = wrapper.find('tbody tr')
    expect(row.text()).toContain('Google Workspace')
    expect(row.text()).toContain(client.full_name)
    expect(row.find('button[aria-label="Редагувати"]').exists()).toBe(false)
    expect(row.find('button[aria-label="Видалити"]').exists()).toBe(false)

    await row.find('button[aria-label="Показати пароль"]').trigger('click')
    await flushPromises()
    expect(row.find('.credential-table-row__secret').text()).toBe('Xk9#mQ2!vR7p')
  })
})

describe('Admin: user access', () => {
  const access: UserAccess = {
    credentials: [
      {
        credential: makeCredential({ client: { id: CLIENT_ID, full_name: client.full_name } }),
        direct: true,
        via_clients: [{ id: CLIENT_ID, full_name: client.full_name }],
      },
    ],
    clients: [
      {
        client: { id: CLIENT_ID, full_name: client.full_name },
        credential_count: 2,
        granted_at: '2026-11-20T10:00:00Z',
      },
    ],
  }

  async function openUser(extra: Parameters<typeof mockApi>[0] = {}) {
    const fetchMock = mockApi({
      [`GET /api/users/${employee.id}`]: () => jsonResponse(employee),
      [`GET /api/users/${employee.id}/access`]: () => jsonResponse(access),
      ...extra,
    })
    const app = await mountApp(`/users/${employee.id}`, { user: makeUser() })
    await vi.waitFor(() => expect(app.wrapper.find('.user-access__table').exists()).toBe(true))
    return { ...app, fetchMock }
  }

  it('shows why the user has each password (US-15)', async () => {
    const { wrapper } = await openUser()

    const row = wrapper.find('.user-access__table tbody tr')
    expect(row.text()).toContain('Напряму')
    expect(row.text()).toContain(`Клієнт: ${client.full_name}`)
    expect(wrapper.find('.user-access__chips').text()).toContain(client.full_name)
  })

  it('grants the passwords ticked in the dialog (US-12, US-14)', async () => {
    const other = makeCredential({
      id: '00000000-0000-7000-8000-0000000000c2',
      login: 'sales@demo-company.ua',
    })
    const { wrapper, fetchMock } = await openUser({
      'GET /api/credentials': () => page([makeCredential(), other]),
      'GET /api/clients': () => page([client], { credential_total: 2 }),
      [`POST /api/users/${employee.id}/access`]: () =>
        jsonResponse({ credentials_added: 1, clients_added: 0 }),
    })

    const add = wrapper.findAll('button').find((button) => button.text() === 'Додати доступ')
    await add!.trigger('click')
    await vi.waitFor(() =>
      expect(document.body.textContent).toContain('Google Workspace · sales@demo-company.ua'),
    )

    // The direct grant is shown as already given and cannot be ticked again.
    const boxes = [...document.body.querySelectorAll<HTMLInputElement>('.grant-access__item input')]
    expect(boxes[0]!.checked && boxes[0]!.disabled).toBe(true)
    boxes[1]!.click()
    await flushPromises()
    dialogButton('Надати доступ (1)')!.click()
    await flushPromises()

    const call = fetchMock.mock.calls.find(([, init]) => init?.method === 'POST')!
    expect(JSON.parse(String(call[1]!.body))).toEqual({
      credential_ids: [other.id],
      client_ids: [],
    })
  })

  it('suggests changing the password after the last path is revoked (US-16)', async () => {
    const { wrapper } = await openUser({
      [`DELETE /api/users/${employee.id}/access/credentials/${CREDENTIAL_ID}`]: () =>
        jsonResponse({ still_accessible: false }),
    })

    const revoke = wrapper.findAll('button').find((button) => button.text() === 'Забрати доступ')
    await revoke!.trigger('click')
    await flushPromises()
    dialogButton('Забрати доступ')!.click()

    await vi.waitFor(() => expect(document.body.textContent).toContain('Змінити пароль?'))
  })
})

describe('Admin: clients', () => {
  it('lists clients with counters', async () => {
    mockApi({ 'GET /api/clients': () => page([client], { credential_total: 2 }) })
    const { wrapper } = await mountApp('/clients', { user: makeUser() })

    expect(wrapper.findAll('.base-stat-card__value').map((card) => card.text())).toEqual([
      '1',
      '2',
    ])
    expect(wrapper.find('tbody tr').text()).toContain(client.full_name)
  })

  it('is not reachable by regular users', async () => {
    mockApi({
      'GET /api/me/credentials': () => page([], { source_total: 0, sources: [] }),
    })
    const { router } = await mountApp('/clients', { user: employee })

    expect(router.currentRoute.value.name).not.toBe('clients')
  })
})
