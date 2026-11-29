import { flushPromises } from '@vue/test-utils'
import { afterEach, describe, expect, it, vi } from 'vitest'

import type { RotationJobDetail, RotationTask } from '@/api/types'
import {
  CREDENTIAL_ID,
  jsonResponse,
  makeCredential,
  makeUser,
  mockApi,
  mountApp,
  page,
} from '@/test/utils'

const admin = makeUser()
const employee = makeUser({
  id: '00000000-0000-7000-8000-000000000002',
  login: 'ivan.petrenko',
  full_name: 'Іван Петренко',
  role: 'user',
})
const JOB_ID = '00000000-0000-7000-8000-0000000000e1'
const TASK_ID = '00000000-0000-7000-8000-0000000000f1'

function makeTask(overrides: Partial<RotationTask> = {}): RotationTask {
  return {
    id: TASK_ID,
    job_id: JOB_ID,
    credential: makeCredential({
      status: 'rotation_pending',
      source: {
        id: '00000000-0000-7000-8000-0000000000a1',
        name: 'Google Workspace',
        url: 'https://workspace.google.com',
        has_logo: false,
      },
    }),
    provider: 'manual',
    status: 'manual_required',
    priority: true,
    note: null,
    created_at: '2026-11-29T10:00:00Z',
    completed_by: null,
    completed_at: null,
    exposure: { purpose: 'copy', at: new Date(Date.now() - 2 * 86_400_000).toISOString() },
    ...overrides,
  }
}

function makeJob(overrides: Partial<RotationJobDetail> = {}): RotationJobDetail {
  return {
    id: JOB_ID,
    trigger: 'offboarding',
    status: 'needs_attention',
    target_user: { ...employee, status: 'offboarded' },
    target_source: null,
    initiated_by: admin,
    skipped_count: 0,
    created_at: '2026-11-29T10:00:00Z',
    finished_at: null,
    progress: { total: 1, done: 0, manual_required: 1, cancelled: 0 },
    tasks: [makeTask()],
    ...overrides,
  }
}

afterEach(() => {
  document.body.innerHTML = ''
})

const dialogButton = (text: string) =>
  [...document.body.querySelectorAll<HTMLButtonElement>('[role="dialog"] button')].find(
    (button) => button.textContent?.trim() === text,
  )

const typeInDialog = async (value: string) => {
  const input = document.body.querySelector<HTMLInputElement>('[role="dialog"] input')!
  input.value = value
  input.dispatchEvent(new Event('input'))
  await flushPromises()
}

describe('Offboarding (US-20)', () => {
  it('lists the passwords to change and opens the job after confirming', async () => {
    const fetchMock = mockApi({
      [`GET /api/users/${employee.id}`]: () => jsonResponse(employee),
      [`GET /api/users/${employee.id}/access`]: () =>
        jsonResponse({ credentials: [], clients: [] }),
      [`GET /api/users/${employee.id}/offboard`]: () =>
        jsonResponse({ credentials: [{ credential: makeCredential(), revealed: true }] }),
      [`POST /api/users/${employee.id}/offboard`]: () => jsonResponse(makeJob()),
      [`GET /api/rotation/jobs/${JOB_ID}`]: () => jsonResponse(makeJob()),
    })
    const { wrapper, router } = await mountApp(`/users/${employee.id}`, { user: admin })
    await vi.waitFor(() => expect(wrapper.text()).toContain('Звільнити'))

    const offboard = wrapper.findAll('button').find((button) => button.text() === 'Звільнити')
    await offboard!.trigger('click')
    await vi.waitFor(() =>
      expect(document.body.textContent).toContain('office@demo-company.ua'),
    )
    expect(document.body.textContent).toContain('Переглядав')

    // Locked until the full name is typed.
    expect(dialogButton('Звільнити')!.disabled).toBe(true)
    await typeInDialog('Іван Петренко')
    dialogButton('Звільнити')!.click()

    await vi.waitFor(() => expect(router.currentRoute.value.name).toBe('rotation-job'))
    const posted = fetchMock.mock.calls.some(
      ([url, init]) => String(url).endsWith('/offboard') && init?.method === 'POST',
    )
    expect(posted).toBe(true)
    await vi.waitFor(() => expect(wrapper.text()).toContain('0 з 1'))
  })
})

describe('Manual queue (US-22)', () => {
  it('shows the new password, links to the site and confirms after the undo window', async () => {
    vi.useFakeTimers({ shouldAdvanceTime: true })
    const fetchMock = mockApi({
      'GET /api/rotation/tasks': () => page([makeTask()], { open_total: 1 }),
      'GET /api/rotation/jobs': () => page([makeJob()]),
      [`POST /api/rotation/tasks/${TASK_ID}/reveal`]: () =>
        jsonResponse({ password: 'N3w-Gen3rated!pass' }),
      [`POST /api/rotation/tasks/${TASK_ID}/confirm`]: () =>
        jsonResponse(makeTask({ status: 'done', completed_by: admin })),
    })
    const { wrapper } = await mountApp('/rotation', { user: admin })
    await vi.waitFor(() => expect(wrapper.find('.rotation-task-row').exists()).toBe(true))
    const confirmed = () =>
      fetchMock.mock.calls.some(([url]) => String(url).endsWith(`/tasks/${TASK_ID}/confirm`))

    const row = wrapper.find('.rotation-task-row')
    // Open rows don't repeat "needs manual change"; they say what the person did instead.
    expect(row.text()).not.toContain('Потребує ручної зміни')
    expect(row.text()).toContain('Скопійовано')
    expect(row.find('a[href="https://workspace.google.com"]').text()).toContain('Відкрити сайт')
    await row.find('button[aria-label="Показати пароль"]').trigger('click')
    await flushPromises()
    expect(row.find('.rotation-task-row__secret').text()).toBe('N3w-Gen3rated!pass')

    const button = (text: string) => row.findAll('button').find((b) => b.text() === text)
    const confirmButton = () => button('Змінив — підтвердити')!
    // Outlined until the admin starts on the row; opening the site makes it the next step.
    expect(confirmButton().classes()).toContain('base-button--outline')
    await row.find('a[href="https://workspace.google.com"]').trigger('click')
    expect(confirmButton().classes()).toContain('base-button--success')
    expect(row.classes()).toContain('rotation-task-row--started')

    // A misclick is undone before anything is sent...
    await confirmButton().trigger('click')
    expect(row.text()).toContain('Змінено')
    await button('Скасувати')!.trigger('click')
    await vi.advanceTimersByTimeAsync(6_000)
    expect(confirmed()).toBe(false)
    // ...otherwise the change is confirmed once the undo window has passed.
    await confirmButton().trigger('click')
    await vi.advanceTimersByTimeAsync(6_000)
    await flushPromises()
    expect(confirmed()).toBe(true)
    vi.useRealTimers()
  })

  it('asks for a reason before skipping a change', async () => {
    const fetchMock = mockApi({
      'GET /api/rotation/tasks': () => page([makeTask()], { open_total: 1 }),
      'GET /api/rotation/jobs': () => page([makeJob()]),
      [`POST /api/rotation/tasks/${TASK_ID}/cancel`]: () =>
        jsonResponse(makeTask({ status: 'cancelled', note: 'Акаунт уже видалено' })),
    })
    const { wrapper } = await mountApp('/rotation', { user: admin })
    await vi.waitFor(() => expect(wrapper.find('.rotation-task-row').exists()).toBe(true))

    const skip = wrapper.find('.rotation-task-row').findAll('button').find((b) => b.text() === 'Пропустити')
    await skip!.trigger('click')
    await flushPromises()
    expect(dialogButton('Пропустити')!.disabled).toBe(true)
    const chip = [...document.body.querySelectorAll<HTMLButtonElement>('[role="dialog"] button')].find(
      (b) => b.textContent?.trim() === 'Акаунт уже видалено',
    )
    chip!.click()
    await flushPromises()
    dialogButton('Пропустити')!.click()
    await flushPromises()

    const call = fetchMock.mock.calls.find(([url]) => String(url).endsWith(`/tasks/${TASK_ID}/cancel`))
    expect(JSON.parse(String(call![1]!.body))).toEqual({ note: 'Акаунт уже видалено' })
  })

  it('offers to change a single password from its row', async () => {
    const fetchMock = mockApi({
      'GET /api/sources/00000000-0000-7000-8000-0000000000a1': () =>
        jsonResponse({
          id: '00000000-0000-7000-8000-0000000000a1',
          name: 'Google Workspace',
          url: null,
          password_policy: null,
          credential_count: 1,
          created_at: '2026-11-01T09:00:00Z',
          has_logo: false,
        }),
      'GET /api/sources/00000000-0000-7000-8000-0000000000a1/credentials': () =>
        page([makeCredential()]),
      [`POST /api/credentials/${CREDENTIAL_ID}/rotate`]: () =>
        jsonResponse(makeJob({ trigger: 'single' })),
    })
    const { wrapper } = await mountApp('/sources/00000000-0000-7000-8000-0000000000a1', {
      user: admin,
    })
    await vi.waitFor(() => expect(wrapper.find('tbody tr').exists()).toBe(true))

    // Less frequent actions sit in the row's "⋯" menu.
    await wrapper.find('tbody button[aria-label="Більше дій"]').trigger('keydown', { key: 'Enter' })
    await flushPromises()
    const item = [...document.body.querySelectorAll<HTMLElement>('[role="menuitem"]')].find(
      (element) => element.textContent?.includes('Змінити пароль'),
    )
    item!.click()
    await vi.waitFor(() => expect(dialogButton('Запустити')).toBeTruthy())
    dialogButton('Запустити')!.click()
    await flushPromises()

    expect(
      fetchMock.mock.calls.some(([url, init]) =>
        String(url).endsWith(`/credentials/${CREDENTIAL_ID}/rotate`) && init?.method === 'POST',
      ),
    ).toBe(true)
  })

  it('is not reachable by regular users', async () => {
    mockApi({
      'GET /api/me/credentials': () => page([], { source_total: 0, sources: [] }),
    })
    const { router } = await mountApp('/rotation', { user: employee })

    expect(router.currentRoute.value.name).not.toBe('rotation')
  })
})
