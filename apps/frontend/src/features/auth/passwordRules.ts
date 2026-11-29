/**
 * Client-side copy of the backend account-password rules (src/auth/password_rules.py),
 * used for live feedback. The server stays authoritative and re-checks everything.
 */
import type { ZxcvbnFactory } from '@zxcvbn-ts/core'

export const MIN_PASSWORD_LENGTH = 12
export const MAX_PASSWORD_LENGTH = 128
export const MIN_STRENGTH_SCORE = 3
const SCORED_PREFIX = 72
const MIN_PERSONAL_WORD = 4

export type PasswordIssue =
  | 'password_too_short'
  | 'password_too_long'
  | 'password_too_weak'
  | 'password_contains_personal_info'

export interface PasswordAssessment {
  /** zxcvbn score 0–4, or null while the checker is loading. */
  score: number | null
  issue: PasswordIssue | null
}

/** A login and a full name split into the words a person might reuse. */
export function personalInputs(...values: (string | null | undefined)[]): string[] {
  return values
    .filter((value): value is string => Boolean(value))
    .flatMap((value) => [value, ...value.split(/[\s._-]+/).filter((part) => part.length > 2)])
    .map((value) => value.toLowerCase())
}

let checker: Promise<ZxcvbnFactory> | null = null

/** The dictionaries are large, so they load only when a password is actually assessed. */
export function loadChecker(): Promise<ZxcvbnFactory> {
  checker ??= Promise.all([
    import('@zxcvbn-ts/core'),
    import('@zxcvbn-ts/language-common'),
    import('@zxcvbn-ts/language-en'),
  ]).then(
    ([core, common, en]) =>
      new core.ZxcvbnFactory({
        graphs: common.adjacencyGraphs,
        dictionary: { ...common.dictionary, ...en.dictionary },
      }),
  )
  return checker
}

export function assess(
  password: string,
  inputs: string[],
  zxcvbn: ZxcvbnFactory | null,
): PasswordAssessment {
  const normalized = password.normalize('NFKC')
  const length = [...normalized].length // characters, not UTF-16 units
  if (length < MIN_PASSWORD_LENGTH) return { score: null, issue: 'password_too_short' }
  if (length > MAX_PASSWORD_LENGTH) return { score: null, issue: 'password_too_long' }

  const lowered = normalized.toLowerCase()
  if (inputs.some((word) => word.length >= MIN_PERSONAL_WORD && lowered.includes(word))) {
    return { score: 0, issue: 'password_contains_personal_info' }
  }
  if (!zxcvbn) return { score: null, issue: null }

  const { score } = zxcvbn.check(normalized.slice(0, SCORED_PREFIX), inputs)
  return { score, issue: score < MIN_STRENGTH_SCORE ? 'password_too_weak' : null }
}
