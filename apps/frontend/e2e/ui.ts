import { expect, type Locator, type Page } from '@playwright/test'

export async function signIn(page: Page, login: string, password: string): Promise<void> {
  await page.goto('/login')
  await page.getByLabel('Логін').fill(login)
  await page.getByLabel('Пароль', { exact: true }).fill(password)
  await page.getByRole('button', { name: 'Увійти' }).click()
  // Wait for the sign-in to finish; navigating away earlier would abort the request.
  await expect(page).not.toHaveURL(/\/login/)
}

export const row = (page: Page, text: string): Locator =>
  page.getByRole('row').filter({ hasText: text })

/** True when nothing (a dialog, an overlay) covers the element's centre. */
export async function isOnTop(element: Locator): Promise<boolean> {
  return element.evaluate((node) => {
    const box = node.getBoundingClientRect()
    const hit = document.elementFromPoint(box.x + box.width / 2, box.y + box.height / 2)
    return hit !== null && (hit === node || node.contains(hit))
  })
}
