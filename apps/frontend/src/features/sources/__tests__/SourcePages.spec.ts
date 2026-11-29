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
