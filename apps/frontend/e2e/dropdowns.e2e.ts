import { expect, test } from '@playwright/test'

import { ADMIN_LOGIN, ADMIN_PASSWORD, AdminApi, uniqueSuffix } from './api'
import { isOnTop, signIn } from './ui'

test('dropdowns open on click, filter as you type and sit above dialogs', async ({
  page,
  request,
}) => {
  const id = uniqueSuffix()
  const admin = await AdminApi.signIn(request)
  const clientName = `ТОВ «Випадайка ${id}»`
  const client = await admin.createClient(clientName)
  const user = await admin.createUser(`dropdown.${id}`, `Перевірка Списків ${id}`)

  try {
    await signIn(page, ADMIN_LOGIN, ADMIN_PASSWORD)

    // ---- On a page: the status filter of the user list ----
    await page.goto('/users')
    const status = page.getByRole('combobox', { name: 'Статус' })
    await status.click() // the field itself, not only the chevron
    const blocked = page.getByRole('option', { name: 'Заблокований' })
    await expect(blocked).toBeVisible()
    expect(await isOnTop(blocked)).toBe(true)
    await page.keyboard.type('звіл') // typing replaces the shown label and filters
    await expect(page.getByRole('option')).toHaveText(['Звільнений'])
    await page.getByRole('option', { name: 'Звільнений' }).click()
    await expect(page).toHaveURL(/status=offboarded/)

    // ---- Inside a dialog: the client filter of "Додати доступ" ----
    await page.goto(`/users/${user.user.id}`)
    await page.getByRole('button', { name: 'Додати доступ' }).click()
    const dialog = page.getByRole('dialog')
    await dialog.getByRole('combobox', { name: 'Клієнт' }).click()
    const option = page.getByRole('option', { name: clientName })
    await expect(option).toBeVisible()
    // The list must be drawn over the dialog, not hidden behind it.
    expect(await isOnTop(option)).toBe(true)
    await page.keyboard.type(`Випадайка ${id}`)
    await expect(page.getByRole('option')).toHaveText([clientName])
    await option.click()
    await expect(dialog.getByRole('combobox', { name: 'Клієнт' })).toHaveValue(clientName)
  } finally {
    await admin.deleteUser(user.user.id)
    await admin.deleteClient(client.id)
  }
})
