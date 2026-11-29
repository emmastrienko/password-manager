import { keepPreviousData, useMutation, useQuery, useQueryClient } from '@tanstack/vue-query'
import { computed, toValue, type MaybeRefOrGetter } from 'vue'

import type { Client, ClientCreate, ClientUpdate } from '@/api/types'
import { clientsApi, type ClientListParams } from '@/features/clients/api'

export const clientKeys = {
  all: ['clients'] as const,
  lists: () => [...clientKeys.all, 'list'] as const,
  list: (params: ClientListParams) => [...clientKeys.lists(), params] as const,
  options: () => [...clientKeys.all, 'options'] as const,
  detail: (id: string) => [...clientKeys.all, 'detail', id] as const,
  grantees: (id: string) => [...clientKeys.all, 'grantees', id] as const,
}

/** The API page size cap; also the size of the client picker (see useClientOptions). */
export const CLIENT_OPTIONS_LIMIT = 100

export function useClientListQuery(params: MaybeRefOrGetter<ClientListParams>) {
  return useQuery({
    queryKey: computed(() => clientKeys.list(toValue(params))),
    queryFn: () => clientsApi.list(toValue(params)),
    placeholderData: keepPreviousData,
  })
}

/** Options for client pickers. The picker filters as you type, on the client side. */
export function useClientOptions(enabled: MaybeRefOrGetter<boolean> = true) {
  const query = useQuery({
    queryKey: clientKeys.options(),
    queryFn: () => clientsApi.list({ limit: CLIENT_OPTIONS_LIMIT, offset: 0 }),
    enabled: computed(() => toValue(enabled)),
    staleTime: 60_000,
  })
  return computed(() =>
    (query.data.value?.items ?? []).map((client) => ({ value: client.id, label: client.full_name })),
  )
}

export function useClientQuery(id: MaybeRefOrGetter<string>) {
  return useQuery({
    queryKey: computed(() => clientKeys.detail(toValue(id))),
    queryFn: () => clientsApi.get(toValue(id)),
  })
}

export function useClientGranteesQuery(id: MaybeRefOrGetter<string>) {
  return useQuery({
    queryKey: computed(() => clientKeys.grantees(toValue(id))),
    queryFn: () => clientsApi.grantees(toValue(id)),
  })
}

export function useCreateClient() {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: (data: ClientCreate) => clientsApi.create(data),
    onSuccess: (client) => {
      queryClient.setQueryData(clientKeys.detail(client.id), client)
      void queryClient.invalidateQueries({ queryKey: clientKeys.all })
    },
  })
}

export function useUpdateClient(id: MaybeRefOrGetter<string>) {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: (data: ClientUpdate) => clientsApi.update(toValue(id), data),
    onSuccess: (client: Client) => {
      queryClient.setQueryData(clientKeys.detail(client.id), client)
      void queryClient.invalidateQueries({ queryKey: clientKeys.lists() })
      void queryClient.invalidateQueries({ queryKey: clientKeys.options() })
      // Credential rows show the client's name.
      void queryClient.invalidateQueries({ queryKey: ['credentials'] })
    },
  })
}

export function useDeleteClient(id: MaybeRefOrGetter<string>) {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: () => clientsApi.remove(toValue(id)),
    onSuccess: () => {
      queryClient.removeQueries({ queryKey: clientKeys.detail(toValue(id)) })
      void queryClient.invalidateQueries({ queryKey: clientKeys.all })
      // Its passwords were unlinked and access through it was revoked.
      void queryClient.invalidateQueries({ queryKey: ['credentials'] })
      void queryClient.invalidateQueries({ queryKey: ['access'] })
    },
  })
}
