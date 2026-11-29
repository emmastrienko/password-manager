import { flushPromises } from '@vue/test-utils'
import { afterEach, describe, expect, it, vi } from 'vitest'

import {
  CREDENTIAL_ID,
  jsonResponse,
  makeCredential,
  makeSource,
  makeUser,
  mockApi,
  mountApp,
  page,
  SOURCE_ID,
} from '@/test/utils'

afterEach(() => {
  vi.useRealTimers()
  document.body.innerHTML = ''
})

describe('SourceListPage', () => {
  it('lists sources with counters and short hosts', async () => {
    mockApi({ 'GET /api/sources': () => page([makeSource()], { credential_total: 7 }) })
    const { wrapper } = await mountApp('/sources', { user: makeUser() })

    const values = wrapper.findAll('.base-stat-card__value').map((card) => card.text())
    expect(values).toEqual(['1', '7'])
    const row = wrapper.find('tbody tr')
    expect(row.text()).toContain('Google Workspace')
    expect(row.text()).toContain('workspace.google.com')
    expect(row.text()).not.toContain('www.')
  })

  it('filters by source and deletes a source from its row (ТЗ 1.2, 1.3)', async () => {
    const fetchMock = mockApi({
      'GET /api/sources': () => page([makeSource()], { credential_total: 1 }),
      [`DELETE /api/sources/${SOURCE_ID}`]: () => new Response(null, { status: 204 }),
    })
    const { wrapper } = await mountApp(`/sources?source=${SOURCE_ID}`, { user: makeUser() })

    const listCall = fetchMock.mock.calls
      .map(([url]) => new URL(String(url), 'http://x'))
      .find((url) => url.pathname === '/api/sources' && url.searchParams.get('limit') === '50')!
    expect(listCall.searchParams.get('source_id')).toBe(SOURCE_ID)

    const row = wrapper.find('tbody tr')
    expect(row.findAll('button').some((b) => b.text() === 'Додати пароль')).toBe(true)
    await row.find('button[aria-label="Видалити джерело Google Workspace"]').trigger('click')
    await flushPromises()
    const confirm = () =>
      [...document.body.querySelectorAll<HTMLButtonElement>('[role="dialog"] button')].find(
        (b) => b.textContent?.trim() === 'Видалити',
      )!
    // Typing the name is required before deleting, as on the source page.
    expect(confirm().disabled).toBe(true)
    const input = document.body.querySelector<HTMLInputElement>('[role="dialog"] input')!
    input.value = 'Google Workspace'
    input.dispatchEvent(new Event('input'))
    await flushPromises()
    confirm().click()
    await flushPromises()

    expect(fetchMock.mock.calls.some(([, init]) => init?.method === 'DELETE')).toBe(true)
  })

  it('shows regular users their own passwords instead of sources', async () => {
    const fetchMock = mockApi({
      'GET /api/me/credentials': () => page([], { source_total: 0, sources: [] }),
    })
    const { wrapper } = await mountApp('/sources', { user: makeUser({ role: 'user' }) })

    await vi.waitFor(() => expect(wrapper.text()).toContain('Доступів поки немає'))
    const paths = fetchMock.mock.calls.map(([url]) => new URL(String(url), 'http://x').pathname)
    expect(paths).toEqual(['/api/me/credentials'])
  })
})

describe('SourceDetailPage credentials', () => {
  async function openSource(extra: Record<string, Parameters<typeof mockApi>[0][string]> = {}) {
    const fetchMock = mockApi({
      [`GET /api/sources/${SOURCE_ID}`]: () => jsonResponse(makeSource()),
      [`GET /api/sources/${SOURCE_ID}/credentials`]: () => page([makeCredential()]),
      ...extra,
    })
    const app = await mountApp(`/sources/${SOURCE_ID}`, { user: makeUser() })
    await vi.waitFor(() => expect(app.wrapper.find('tbody tr').exists()).toBe(true))
    return { ...app, fetchMock }
  }

  it('keeps the password masked until it is revealed', async () => {
    const { wrapper } = await openSource({
      [`POST /api/credentials/${CREDENTIAL_ID}/reveal`]: () =>
        jsonResponse({ password: 'Xk9#mQ2!vR7p', comment: null }),
    })

    const secret = wrapper.find('.credential-table-row__secret')
    expect(secret.text()).not.toContain('Xk9')

    await wrapper.find('button[aria-label="Показати пароль"]').trigger('click')
    await flushPromises()

    expect(secret.text()).toBe('Xk9#mQ2!vR7p')
    expect(wrapper.find('button[aria-label="Приховати пароль"]').exists()).toBe(true)
  })

  it('saves an inline edit with the version it was based on', async () => {
    const { wrapper, fetchMock } = await openSource({
      [`PATCH /api/credentials/${CREDENTIAL_ID}`]: () =>
        jsonResponse(makeCredential({ login: 'it@demo-company.ua', version: 4 })),
    })

    await wrapper.find('button[aria-label="Редагувати"]').trigger('click')
    await wrapper.find('tbody input').setValue('it@demo-company.ua')
    const save = wrapper.findAll('tbody button').find((button) => button.text() === 'Зберегти')
    await save!.trigger('click')
    await flushPromises()
    const confirm = [...document.body.querySelectorAll('button')].find(
      (button) => button.textContent?.trim() === 'Зберегти' && !wrapper.element.contains(button),
    )
    confirm!.click()
    await flushPromises()

    const call = fetchMock.mock.calls.find(([, init]) => init?.method === 'PATCH')!
    expect(JSON.parse(String(call[1]!.body))).toEqual({ login: 'it@demo-company.ua' })
    expect((call[1]!.headers as Record<string, string>)['If-Match']).toBe('"3"')
  })

  it('tells the admin when someone else saved first', async () => {
    const { wrapper } = await openSource({
      [`PATCH /api/credentials/${CREDENTIAL_ID}`]: () =>
        jsonResponse({ code: 'credential_changed', message: 'Changed' }, 409),
    })

    await wrapper.find('button[aria-label="Редагувати"]').trigger('click')
    await wrapper.find(`#credential-password-${CREDENTIAL_ID}`).setValue('N3w-Passw0rd!x')
    const save = wrapper.findAll('tbody button').find((button) => button.text() === 'Зберегти')
    await save!.trigger('click')
    await flushPromises()
    const confirm = [...document.body.querySelectorAll('button')].find(
      (button) => button.textContent?.trim() === 'Зберегти' && !wrapper.element.contains(button),
    )
    confirm!.click()
    await flushPromises()

    await vi.waitFor(() =>
      expect(document.body.textContent).toContain('Дані змінено іншим адміністратором'),
    )
  })
})

describe('SourceDetailPage: who has access (ТЗ 4.1–4.4)', () => {
  const OLHA = '00000000-0000-7000-8000-000000000003'
  const grantees = [
    {
      user: { id: '00000000-0000-7000-8000-000000000002', login: 'ivan', full_name: 'Іван Петренко', status: 'active' },
      granted_at: '2026-11-20T10:00:00Z',
      direct: true,
      via_client: null,
    },
    {
      user: { id: OLHA, login: 'olha', full_name: 'Ольга Коваль', status: 'active' },
      granted_at: '2026-11-21T10:00:00Z',
      direct: false,
      via_client: { id: '00000000-0000-7000-8000-0000000000d1', full_name: 'ТОВ Акме' },
    },
  ]

  it('counts people with access, filters by user and lists them per password', async () => {
    const fetchMock = mockApi({
      [`GET /api/sources/${SOURCE_ID}`]: () => jsonResponse(makeSource()),
      [`GET /api/sources/${SOURCE_ID}/credentials`]: () =>
        page([{ ...makeCredential(), user_count: 2 }], {
          user_total: 2,
          users: grantees.map((grantee) => grantee.user),
        }),
      [`GET /api/credentials/${CREDENTIAL_ID}/access`]: () => jsonResponse(grantees),
      [`DELETE /api/users/${OLHA}/access/clients/00000000-0000-7000-8000-0000000000d1`]: () =>
        new Response(null, { status: 204 }),
    })
    const { wrapper } = await mountApp(`/sources/${SOURCE_ID}`, { user: makeUser() })
    await vi.waitFor(() => expect(wrapper.find('tbody tr').exists()).toBe(true))

    expect(wrapper.findAll('.base-stat-card__value').map((card) => card.text())).toEqual(['1', '2'])
    await wrapper.find('.credential-table-row__people').trigger('click')
    await vi.waitFor(() => expect(document.body.textContent).toContain('Ольга Коваль'))
    expect(document.body.textContent).toContain('Користувачі з доступом')
    expect(document.body.textContent).toContain('Клієнт: ТОВ Акме')

    // Access through the client is taken away only after a warning about the whole client.
    const items = [...document.body.querySelectorAll<HTMLElement>('.credential-access__item')]
    ;[...items[1]!.querySelectorAll('button')].find((b) => b.textContent?.trim() === 'Забрати доступ')!.click()
    await vi.waitFor(() => expect(document.body.textContent).toContain('Буде забрано доступ до всіх паролів'))
    const confirm = [...document.body.querySelectorAll<HTMLButtonElement>('[role="alertdialog"] button, [role="dialog"] button')]
      .filter((b) => b.textContent?.trim() === 'Забрати доступ')
      .at(-1)!
    confirm.click()
    await flushPromises()

    expect(
      fetchMock.mock.calls.some(
        ([url, init]) => init?.method === 'DELETE' && String(url).includes(`/users/${OLHA}/access/clients/`),
      ),
    ).toBe(true)
  })
})
