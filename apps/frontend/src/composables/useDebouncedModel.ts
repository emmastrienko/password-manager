import { onBeforeUnmount, ref, watch, type Ref } from 'vue'

/**
 * A local input value that is written to `commit` `delay` ms after the last keystroke,
 * and follows `source` when it changes elsewhere (e.g. a "reset filters" button).
 */
export function useDebouncedModel(
  source: () => string,
  commit: (value: string) => void,
  delay = 300,
): Ref<string> {
  const local = ref(source())
  let timer: ReturnType<typeof setTimeout> | undefined

  watch(source, (value) => {
    if (value !== local.value) local.value = value
  })

  watch(local, (value) => {
    clearTimeout(timer)
    if (value === source()) return
    timer = setTimeout(() => commit(value), delay)
  })

  onBeforeUnmount(() => clearTimeout(timer))

  return local
}
