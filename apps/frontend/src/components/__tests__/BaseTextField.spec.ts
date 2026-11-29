import { mount } from '@vue/test-utils'
import { describe, expect, it } from 'vitest'

import { i18n } from '@/app/i18n'
import BaseTextField from '@/components/BaseTextField.vue'

const mountField = (type: 'text' | 'password') =>
  mount(BaseTextField, {
    props: { label: 'Пароль', type, modelValue: 's3cret' },
    global: { plugins: [i18n] },
  })

describe('BaseTextField', () => {
  it('toggles a password between hidden and visible', async () => {
    const wrapper = mountField('password')
    const toggle = wrapper.get('button')

    expect(wrapper.get('input').attributes('type')).toBe('password')
    expect(toggle.attributes('aria-label')).toBe('Показати пароль')
    expect(toggle.attributes('aria-pressed')).toBe('false')

    await toggle.trigger('click')

    expect(wrapper.get('input').attributes('type')).toBe('text')
    expect(toggle.attributes('aria-label')).toBe('Показати пароль') // state is in aria-pressed
    expect(toggle.attributes('aria-pressed')).toBe('true')

    await toggle.trigger('click')

    expect(wrapper.get('input').attributes('type')).toBe('password')
  })

  it('shows a closed eye while hidden and an open eye while visible', async () => {
    const wrapper = mountField('password')
    const icon = () => wrapper.get('button svg').classes().join(' ')

    expect(icon()).toMatch(/eye-off/)

    await wrapper.get('button').trigger('click')

    expect(icon()).not.toMatch(/eye-off/)
    expect(icon()).toMatch(/eye/)
  })

  it('has no toggle for regular fields', () => {
    expect(mountField('text').find('button').exists()).toBe(false)
  })
})
