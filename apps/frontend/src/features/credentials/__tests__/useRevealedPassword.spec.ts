import { flushPromises, mount } from '@vue/test-utils'
import { afterEach, describe, expect, it, vi } from 'vitest'
import { defineComponent } from 'vue'

import {
  REVEAL_TIMEOUT_MS,
  useRevealedPassword,
} from '@/features/credentials/useRevealedPassword'
import { jsonResponse, mockApi } from '@/test/utils'

afterEach(() => {
  vi.useRealTimers()
})

function mountRevealer() {
  let api!: ReturnType<typeof useRevealedPassword>
  const wrapper = mount(
    defineComponent({
      setup() {
        api = useRevealedPassword(() => 'credential-1')
        return () => null
      },
    }),
  )
  return { wrapper, api: () => api }
}

describe('useRevealedPassword', () => {
  it('hides the password again after 30 seconds and on unmount', async () => {
    vi.useFakeTimers()
    mockApi({
      'POST /api/credentials/credential-1/reveal': () =>
        jsonResponse({ password: 'secret-value', comment: null }),
    })
    const { wrapper, api } = mountRevealer()

    await api().toggle()
    await flushPromises()
    expect(api().password.value).toBe('secret-value')

    vi.advanceTimersByTime(REVEAL_TIMEOUT_MS)
    expect(api().password.value).toBeNull()

    await api().toggle()
    await flushPromises()
    wrapper.unmount()
    expect(api().password.value).toBeNull()
  })
})
