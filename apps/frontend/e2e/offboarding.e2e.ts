import { expect, test } from '@playwright/test'

import { ADMIN_LOGIN, ADMIN_PASSWORD, AdminApi, EMPLOYEE_PASSWORD, uniqueSuffix } from './api'
import { row, signIn } from './ui'

test('offboarding an employee ends their access and walks the admin through new passwords', async ({
  browser,
  request,
}) => {
  const id = uniqueSuffix()
  const admin = await AdminApi.signIn(request)

  // An employee with one password granted directly and one through a client.
  const source = await admin.createSource(`E2E сервіс ${id}`)
  const client = await admin.createClient(`ТОВ «Е2Е ${id}»`)
  const directLogin = `direct-${id}@example.com`
  const clientLogin = `client-${id}@example.com`
  const direct = await admin.createCredential(source.id, directLogin, 'Old-Direct-Passw0rd!')
  await admin.createCredential(source.id, clientLogin, 'Old-Client-Passw0rd!', client.id)
  const fullName = `Тестовий Працівник ${id}`
  const created = await admin.createUser(`e2e.${id}`, fullName)
  const userId = created.user.id
  await admin.grant(userId, { credential_ids: [direct.id], client_ids: [client.id] })

  try {
    // ---- The employee signs in, sets a password and sees exactly what was granted ----
    const employee = await (await browser.newContext()).newPage()
    await signIn(employee, `e2e.${id}`, created.temporary_password)
    await expect(employee).toHaveURL(/change-password/)
    await employee.getByLabel('Поточний пароль').fill(created.temporary_password)
    await employee.getByLabel('Новий пароль', { exact: true }).fill(EMPLOYEE_PASSWORD)
    await employee.getByLabel('Повторіть новий пароль').fill(EMPLOYEE_PASSWORD)
    await employee.getByRole('button', { name: 'Змінити пароль' }).click()

    await expect(row(employee, directLogin)).toBeVisible() // US-05: a direct grant
    await expect(row(employee, clientLogin)).toBeVisible() // US-13: through the client
    await row(employee, clientLogin).getByRole('button', { name: 'Показати пароль' }).click()
    await expect(row(employee, clientLogin)).toContainText('Old-Client-Passw0rd!')

    // ---- The admin offboards them in one click (US-20) ----
    const adminPage = await (await browser.newContext()).newPage()
    await signIn(adminPage, ADMIN_LOGIN, ADMIN_PASSWORD)
    await adminPage.goto(`/users/${userId}`)
    await adminPage.getByRole('button', { name: 'Звільнити' }).click()

    const dialog = adminPage.getByRole('dialog')
    await expect(dialog).toContainText(directLogin)
    // The password the employee opened is flagged to be changed first.
    await expect(dialog.getByRole('listitem').filter({ hasText: clientLogin })).toContainText(
      'Переглядав',
    )
    const confirm = dialog.getByRole('button', { name: 'Звільнити' })
    await expect(confirm).toBeDisabled()
    await dialog.getByLabel('Щоб підтвердити, введіть ПІБ працівника').fill(fullName)
    await confirm.click()

    // US-21: the job page shows each password and the progress.
    await expect(adminPage).toHaveURL(/\/rotation\/jobs\//)
    await expect(adminPage.getByText('0 з 2 завершено').first()).toBeVisible()
    // The row says what the employee did with it, and links to the site to change it on.
    await expect(row(adminPage, clientLogin)).toContainText('Переглянуто')
    await expect(row(adminPage, clientLogin).getByRole('link', { name: /Відкрити сайт/ })).toHaveAttribute(
      'href',
      /^https:\/\/example\.com\/?$/,
    )

    // The employee's session is over: the next request sends them to the login page.
    await employee.reload()
    await expect(employee).toHaveURL(/\/login/)

    // ---- US-22: the admin sets the new password on the site and confirms it ----
    const task = row(adminPage, clientLogin)
    await task.getByRole('button', { name: 'Показати пароль' }).click()
    await expect(task.locator('code')).not.toContainText('•') // wait for the reveal
    const newPassword = (await task.locator('code').textContent())?.trim()
    expect(newPassword).toBeTruthy()
    await task.getByRole('button', { name: 'Підтвердити' }).click()
    // Confirmed after a few seconds, unless the admin presses "Скасувати" meanwhile.
    await expect(row(adminPage, clientLogin)).toContainText('Змінено', { timeout: 10_000 })
    await expect(adminPage.getByText('1 з 2 завершено').first()).toBeVisible()

    // Everyone with access now gets the new password.
    await adminPage.goto(`/sources/${source.id}`)
    await row(adminPage, clientLogin).getByRole('button', { name: 'Показати пароль' }).click()
    await expect(row(adminPage, clientLogin)).toContainText(newPassword!)
  } finally {
    // Deleting the source also cancels any open password changes.
    await admin.deleteSource(source.id)
    await admin.deleteClient(client.id)
    await admin.deleteUser(userId)
  }
})
