import { describe, expect, it } from 'vitest'

import { ukrainianPlural } from '@/app/i18n'
import { formatDateTime, formatRelative } from '@/utils/format'

const now = new Date('2026-11-29T18:00:00')
const ago = (ms: number) => new Date(now.getTime() - ms).toISOString()
const MINUTE = 60_000
const HOUR = 60 * MINUTE
const DAY = 24 * HOUR

describe('formatDateTime', () => {
  it('is short within the current year and adds the year otherwise', () => {
    expect(formatDateTime('2026-11-29T19:51:00', now)).toBe('29.11, 19:51')
    expect(formatDateTime('2025-03-02T08:05:00', now)).toBe('02.03.2025, 08:05')
    expect(formatDateTime(null, now)).toBeNull()
  })
})

describe('formatRelative', () => {
  it('reads as time ago for the last week', () => {
    expect(formatRelative(ago(20_000), now)).toBe('зараз')
    expect(formatRelative(ago(5 * MINUTE), now)).toBe('5 хв тому')
    expect(formatRelative(ago(2 * HOUR), now)).toBe('2 год тому')
    expect(formatRelative(ago(DAY + HOUR), now)).toBe('учора')
  })

  it('falls back to the short date for older or future moments', () => {
    expect(formatRelative('2026-11-01T10:00:00', now)).toBe('01.11, 10:00')
    expect(formatRelative(new Date(now.getTime() + HOUR).toISOString(), now)).toBe(
      formatDateTime(new Date(now.getTime() + HOUR).toISOString(), now),
    )
  })
})

describe('ukrainianPlural', () => {
  it.each([
    [1, 0],
    [21, 0],
    [2, 1],
    [4, 1],
    [22, 1],
    [5, 2],
    [11, 2],
    [12, 2],
    [14, 2],
    [20, 2],
    [0, 2],
  ])('%i takes plural form %i (задачу · задачі · задач)', (count, form) => {
    expect(ukrainianPlural(count)).toBe(form)
  })
})
