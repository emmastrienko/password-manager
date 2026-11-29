import { mount } from '@vue/test-utils'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { defineComponent } from 'vue'

import { CLIPBOARD_CLEAR_MS, useClipboard } from '@/composables/useClipboard'

let clipboard = ''

function setup() {
  let api!: ReturnType<typeof useClipboard>
  const wrapper = mount(
    defineComponent({
      setup() {
        api = useClipboard()
        return () => null
      },
    }),
  )
  return { ...api, wrapper }
}

beforeEach(() => {
  vi.useFakeTimers()
  clipboard = ''
  Object.defineProperty(navigator, 'clipboard', {
    configurable: true,
    value: {
      writeText: vi.fn(async (value: string) => {
        clipboard = value
      }),
      readText: vi.fn(async () => clipboard),
    },
  })
})

afterEach(() => vi.useRealTimers())

describe('useClipboard', () => {
  it('wipes a copied secret after 30 seconds', async () => {
    const { copySecret } = setup()

    await copySecret('s3cret')
    expect(clipboard).toBe('s3cret')

    await vi.advanceTimersByTimeAsync(CLIPBOARD_CLEAR_MS)
    expect(clipboard).toBe('')
  })

  it('leaves the clipboard alone if something else was copied meanwhile', async () => {
    const { copySecret } = setup()

    await copySecret('s3cret')
    clipboard = 'unrelated text'
    await vi.advanceTimersByTimeAsync(CLIPBOARD_CLEAR_MS)

    expect(clipboard).toBe('unrelated text')
  })

  it('restarts the timer for each copy', async () => {
    const { copySecret } = setup()

    await copySecret('first')
    await vi.advanceTimersByTimeAsync(CLIPBOARD_CLEAR_MS - 1000)
    await copySecret('second')
    await vi.advanceTimersByTimeAsync(CLIPBOARD_CLEAR_MS - 1000)

    expect(clipboard).toBe('second')
    await vi.advanceTimersByTimeAsync(1000)
    expect(clipboard).toBe('')
  })
})
