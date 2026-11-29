import { flushPromises, mount } from '@vue/test-utils'
import { afterEach, describe, expect, it } from 'vitest'

import { i18n } from '@/app/i18n'
import BaseConfirmDialog from '@/components/BaseConfirmDialog.vue'

afterEach(() => {
  document.body.innerHTML = ''
})

async function mountDialog(props: Record<string, unknown> = {}) {
  const wrapper = mount(BaseConfirmDialog, {
    attachTo: document.body,
    props: { open: true, title: 'Видалити?', text: 'Незворотно', confirmLabel: 'Видалити', ...props },
    global: { plugins: [i18n] },
  })
  await flushPromises()
  return wrapper
}

const confirmButton = () => [...document.querySelectorAll('button')].find((b) => b.textContent?.trim() === 'Видалити')!

describe('BaseConfirmDialog', () => {
  it('emits confirm when the button is pressed', async () => {
    const wrapper = await mountDialog()

    confirmButton().click()

    expect(wrapper.emitted('confirm')).toHaveLength(1)
  })

  it('stays locked until the exact confirmation text is typed', async () => {
    await mountDialog({ confirmText: 'Олена Коваль', confirmTextLabel: 'ПІБ' })
    const input = document.querySelector<HTMLInputElement>('input')!

    expect(confirmButton().disabled).toBe(true)

    input.value = 'Олена'
    input.dispatchEvent(new Event('input'))
    await flushPromises()
    expect(confirmButton().disabled).toBe(true)

    input.value = 'Олена Коваль'
    input.dispatchEvent(new Event('input'))
    await flushPromises()
    expect(confirmButton().disabled).toBe(false)
  })

  it('locks the button while the action is pending', async () => {
    await mountDialog({ pending: true })

    expect(confirmButton().disabled).toBe(true)
  })
})
