import { keepPreviousData, useMutation, useQuery, useQueryClient } from '@tanstack/vue-query'
import { computed, toValue, type MaybeRefOrGetter } from 'vue'

import { ApiError } from '@/api/http'
import type { Credential, CredentialCreate, CredentialUpdate } from '@/api/types'
import {
  credentialsApi,
  type CredentialListParams,
  type CredentialSearchParams,
} from '@/features/credentials/api'

export const credentialKeys = {
  all: ['credentials'] as const,
  lists: (sourceId: string) => [...credentialKeys.all, 'list', sourceId] as const,
  list: (sourceId: string, params: CredentialListParams) =>
    [...credentialKeys.lists(sourceId), params] as const,
  search: (params: CredentialSearchParams) => [...credentialKeys.all, 'search', params] as const,
  grantees: (id: string) => [...credentialKeys.all, 'grantees', id] as const,
}

// Secrets are never put in the query cache: reveal results live only in the component
// that asked for them and are dropped when it hides them or unmounts.

export function useCredentialListQuery(
  sourceId: MaybeRefOrGetter<string>,
  params: MaybeRefOrGetter<CredentialListParams>,
) {
  return useQuery({
    queryKey: computed(() => credentialKeys.list(toValue(sourceId), toValue(params))),
    queryFn: () => credentialsApi.list(toValue(sourceId), toValue(params)),
    placeholderData: keepPreviousData,
  })
}

/** Who can see one password (the "Користувачі з доступом" dialog). */
export function useCredentialGranteesQuery(
  id: MaybeRefOrGetter<string>,
  enabled: MaybeRefOrGetter<boolean> = true,
) {
  return useQuery({
    queryKey: computed(() => credentialKeys.grantees(toValue(id))),
    queryFn: () => credentialsApi.grantees(toValue(id)),
    enabled: computed(() => toValue(enabled)),
  })
}

/** All passwords (admin), e.g. of one client or for the grant dialog. */
export function useCredentialSearchQuery(
  params: MaybeRefOrGetter<CredentialSearchParams>,
  enabled: MaybeRefOrGetter<boolean> = true,
) {
  return useQuery({
    queryKey: computed(() => credentialKeys.search(toValue(params))),
    queryFn: () => credentialsApi.search(toValue(params)),
    enabled: computed(() => toValue(enabled)),
    placeholderData: keepPreviousData,
  })
}

/**
 * Credentials appear in several lists (a source, a client, a user's access, "my passwords")
 * and feed the counters of sources and clients, so a change refreshes all of them.
 */
function useCredentialCache() {
  const queryClient = useQueryClient()
  return (): void => {
    for (const key of [credentialKeys.all, ['sources'], ['clients'], ['access'], ['users']]) {
      void queryClient.invalidateQueries({ queryKey: key })
    }
  }
}

export function useCreateCredential(sourceId: MaybeRefOrGetter<string>) {
  const refresh = useCredentialCache()
  return useMutation({
    mutationFn: (data: CredentialCreate) => credentialsApi.create(toValue(sourceId), data),
    onSuccess: refresh,
  })
}

export function useUpdateCredential() {
  const refresh = useCredentialCache()
  return useMutation({
    mutationFn: ({ credential, data }: { credential: Credential; data: CredentialUpdate }) =>
      credentialsApi.update(credential.id, credential.version, data),
    onSuccess: refresh,
    onError: (error) => {
      // Someone else saved first: show the current data so the edit can be redone.
      if (error instanceof ApiError && error.code === 'credential_changed') refresh()
    },
  })
}

export function useDeleteCredential() {
  const refresh = useCredentialCache()
  return useMutation({
    mutationFn: (credential: Credential) => credentialsApi.remove(credential.id),
    onSuccess: refresh,
  })
}
