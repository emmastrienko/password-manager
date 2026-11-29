import { useI18n } from 'vue-i18n'

import { ApiError } from '@/api/http'

/** Maps any thrown value to a Ukrainian message, using the API error `code`. */
export function useErrorMessage() {
  const { t, te } = useI18n()

  return (error: unknown): string => {
    if (error instanceof ApiError) {
      if (te(`errors.${error.code}`)) return t(`errors.${error.code}`)
      if (error.status === 422) return t('errors.validation_error')
    }
    if (error instanceof TypeError) {
      return t('errors.network_error') // fetch rejects with TypeError when offline
    }
    return t('errors.unknown_error')
  }
}
