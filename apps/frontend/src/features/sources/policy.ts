import type { PasswordPolicy } from '@/api/types'

/** Mirrors the backend `PasswordPolicy` defaults (src/passwords/schemas.py). */
export const DEFAULT_POLICY: PasswordPolicy = {
  length: 20,
  lowercase: true,
  uppercase: true,
  digits: true,
  symbols: true,
  symbol_set: '!@#$%^&*()-_=+[]{};:,.?',
  exclude_ambiguous: false,
}
