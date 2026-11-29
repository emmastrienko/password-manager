import { mount } from '@vue/test-utils'
import { describe, expect, it } from 'vitest'

import BaseButton from '@/components/BaseButton.vue'

describe('BaseButton', () => {
  it('renders a primary button of type "button" by default', () => {
    const wrapper = mount(BaseButton, { slots: { default: 'Зберегти' } })

    expect(wrapper.text()).toBe('Зберегти')
    expect(wrapper.attributes('type')).toBe('button')
    expect(wrapper.classes()).toContain('base-button--primary')
  })

  it('applies the danger variant for destructive actions', () => {
    const wrapper = mount(BaseButton, { props: { variant: 'danger' } })

    expect(wrapper.classes()).toContain('base-button--danger')
  })

  it('does not emit clicks when disabled', async () => {
    const wrapper = mount(BaseButton, { props: { disabled: true } })

    await wrapper.trigger('click')

    expect(wrapper.attributes()).toHaveProperty('disabled')
    expect(wrapper.emitted('click')).toBeUndefined()
  })
})
