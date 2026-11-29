import { computed } from 'vue'
import { useRoute, useRouter, type LocationQueryRaw } from 'vue-router'

/**
 * List filters and the page offset kept in the URL query, so a filtered view survives
 * reloads and can be shared as a link. Changing any filter returns to the first page.
 */
export function useListFilters<K extends string>(keys: readonly K[]) {
  const route = useRoute()
  const router = useRouter()

  const read = (name: string): string => {
    const value = route.query[name]
    return typeof value === 'string' ? value : ''
  }

  const filters = computed(
    () => Object.fromEntries(keys.map((key) => [key, read(key)])) as Record<K, string>,
  )
  const offset = computed(() => Math.max(0, Number.parseInt(read('offset'), 10) || 0))
  const isFiltered = computed(() => keys.some((key) => filters.value[key] !== ''))

  function replace(patch: LocationQueryRaw): void {
    const query: LocationQueryRaw = { ...route.query, ...patch }
    for (const [key, value] of Object.entries(query)) {
      if (value === '' || value === undefined || value === null) delete query[key]
    }
    void router.replace({ query })
  }

  return {
    filters,
    offset,
    isFiltered,
    update: (patch: Partial<Record<K, string>>) => replace({ ...patch, offset: undefined }),
    setOffset: (value: number) => replace({ offset: value > 0 ? String(value) : undefined }),
    reset: () =>
      replace(Object.fromEntries([...keys, 'offset'].map((key) => [key, undefined]))),
  }
}
