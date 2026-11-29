import { beforeAll, describe, expect, it } from 'vitest'

import { assess, loadChecker, personalInputs } from '@/features/auth/passwordRules'

const inputs = personalInputs('ivan.petrenko', 'Іван Петренко')
let checker: Awaited<ReturnType<typeof loadChecker>>

beforeAll(async () => {
  checker = await loadChecker()
})

describe('password rules', () => {
  it.each([
    'Vivid-Lantern-Orbit-42',
    'correct horse battery staple',
    'зелений-трамвай-на-даху',
  ])('accepts %s', (password) => {
    expect(assess(password, inputs, checker)).toMatchObject({ issue: null })
  })

  it.each([
    ['Sh0rt!pass', 'password_too_short'],
    ['a'.repeat(129), 'password_too_long'],
    ['aaaaaaaaaaaa', 'password_too_weak'],
    ['password1234', 'password_too_weak'],
    ['Qwerty123456', 'password_too_weak'],
    ['ivan.petrenko2026', 'password_contains_personal_info'],
    ['Петренко-Іван-1990', 'password_contains_personal_info'],
  ])('rejects %s', (password, issue) => {
    expect(assess(password, inputs, checker).issue).toBe(issue)
  })

  it('counts characters, not UTF-16 units', () => {
    // 11 emoji are 22 UTF-16 units but 11 characters.
    expect(assess('🔑'.repeat(11), [], checker).issue).toBe('password_too_short')
  })

  it('waits for the checker before judging strength', () => {
    expect(assess('Vivid-Lantern-Orbit-42', [], null)).toEqual({ score: null, issue: null })
  })
})
