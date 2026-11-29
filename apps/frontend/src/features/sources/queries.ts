import { keepPreviousData, useMutation, useQuery, useQueryClient } from '@tanstack/vue-query'
import { computed, toValue, type MaybeRefOrGetter } from 'vue'

import type { Source, SourceCreate, SourceRef, SourceUpdate } from '@/api/types'
import { sourcesApi, type SourceListParams } from '@/features/sources/api'

export const sourceKeys = {
  all: ['sources'] as const,
  lists: () => [...sourceKeys.all, 'list'] as const,
  options: () => [...sourceKeys.all, 'options'] as const,
  list: (params: SourceListParams) => [...sourceKeys.lists(), params] as const,
  detail: (id: string) => [...sourceKeys.all, 'detail', id] as const,
  logo: (id: string) => [...sourceKeys.all, 'logo', id] as const,
}

export function useSourceListQuery(
  params: MaybeRefOrGetter<SourceListParams>,
  enabled: MaybeRefOrGetter<boolean> = true,
) {
  return useQuery({
    queryKey: computed(() => sourceKeys.list(toValue(params))),
    queryFn: () => sourcesApi.list(toValue(params)),
    enabled: computed(() => toValue(enabled)),
    placeholderData: keepPreviousData,
  })
}

/** The API page size cap; also the size of the source pickers (see useSourceOptions). */
export const SOURCE_OPTIONS_LIMIT = 100

/** Options for source pickers. The picker filters as you type, on the client side. */
export function useSourceOptions(enabled: MaybeRefOrGetter<boolean> = true) {
  const query = useQuery({
    queryKey: sourceKeys.options(),
    queryFn: () => sourcesApi.list({ limit: SOURCE_OPTIONS_LIMIT, offset: 0 }),
    enabled: computed(() => toValue(enabled)),
    staleTime: 60_000,
  })
  return computed(() =>
    (query.data.value?.items ?? []).map((source) => ({ value: source.id, label: source.name })),
  )
}

export function useSourceQuery(id: MaybeRefOrGetter<string>) {
  return useQuery({
    queryKey: computed(() => sourceKeys.detail(toValue(id))),
    queryFn: () => sourcesApi.get(toValue(id)),
  })
}

export function useSourceLogoQuery(source: MaybeRefOrGetter<SourceRef>) {
  return useQuery({
    queryKey: computed(() => sourceKeys.logo(toValue(source).id)),
    queryFn: () => sourcesApi.logo(toValue(source).id),
    enabled: computed(() => toValue(source).has_logo),
    staleTime: Infinity,
    retry: false,
  })
}

/** Keeps the detail cache and the lists in sync after a change. */
export function useSourceCache() {
  const queryClient = useQueryClient()
  return {
    store(source: Source): void {
      queryClient.setQueryData(sourceKeys.detail(source.id), source)
      void queryClient.invalidateQueries({ queryKey: sourceKeys.lists() })
    },
    /** Credential counts changed: refresh lists and the detail. */
    refreshCounts(id: string): void {
      void queryClient.invalidateQueries({ queryKey: sourceKeys.detail(id) })
      void queryClient.invalidateQueries({ queryKey: sourceKeys.lists() })
    },
    forget(id: string): void {
      queryClient.removeQueries({ queryKey: sourceKeys.detail(id) })
      queryClient.removeQueries({ queryKey: sourceKeys.logo(id) })
      void queryClient.invalidateQueries({ queryKey: sourceKeys.lists() })
    },
  }
}

export function useCreateSource() {
  const cache = useSourceCache()
  return useMutation({
    mutationFn: (data: SourceCreate) => sourcesApi.create(data),
    onSuccess: (source) => cache.store(source),
  })
}

export function useUpdateSource(id: MaybeRefOrGetter<string>) {
  const cache = useSourceCache()
  return useMutation({
    mutationFn: (data: SourceUpdate) => sourcesApi.update(toValue(id), data),
    onSuccess: (source) => cache.store(source),
  })
}

export function useDeleteSource(id: MaybeRefOrGetter<string>) {
  const cache = useSourceCache()
  return useMutation({
    mutationFn: () => sourcesApi.remove(toValue(id)),
    onSuccess: () => cache.forget(toValue(id)),
  })
}

export function useUploadLogo(id: MaybeRefOrGetter<string>) {
  const queryClient = useQueryClient()
  const cache = useSourceCache()
  return useMutation({
    mutationFn: (file: File) => sourcesApi.uploadLogo(toValue(id), file),
    onSuccess: (source) => {
      cache.store(source)
      void queryClient.invalidateQueries({ queryKey: sourceKeys.logo(source.id) })
    },
  })
}

export function useDeleteLogo(id: MaybeRefOrGetter<string>) {
  const queryClient = useQueryClient()
  const cache = useSourceCache()
  return useMutation({
    mutationFn: () => sourcesApi.deleteLogo(toValue(id)),
    onSuccess: () => {
      const source = queryClient.getQueryData<Source>(sourceKeys.detail(toValue(id)))
      if (source) cache.store({ ...source, has_logo: false })
      queryClient.removeQueries({ queryKey: sourceKeys.logo(toValue(id)) })
    },
  })
}
