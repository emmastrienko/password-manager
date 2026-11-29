import { createI18n } from 'vue-i18n'

import uk from '@/locales/uk.json'

export type MessageSchema = typeof uk

/**
 * Ukrainian plural forms, for messages written as `one | few | many`:
 * 1, 21 задачу · 2–4, 22 задачі · 5–20, 11–14 задач.
 */
export function ukrainianPlural(count: number): number {
  const n = Math.abs(count)
  if (n % 10 === 1 && n % 100 !== 11) return 0
  if (n % 10 >= 2 && n % 10 <= 4 && (n % 100 < 12 || n % 100 > 14)) return 1
  return 2
}

export const i18n = createI18n<[MessageSchema], 'uk'>({
  legacy: false,
  locale: 'uk',
  fallbackLocale: 'uk',
  messages: { uk },
  pluralRules: { uk: ukrainianPlural },
})
