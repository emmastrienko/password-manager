import { createI18n } from 'vue-i18n'

import uk from '@/locales/uk.json'

export type MessageSchema = typeof uk

export const i18n = createI18n<[MessageSchema], 'uk'>({
  legacy: false,
  locale: 'uk',
  fallbackLocale: 'uk',
  messages: { uk },
})
