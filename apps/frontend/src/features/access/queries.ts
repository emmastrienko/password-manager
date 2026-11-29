import { keepPreviousData, useMutation, useQuery, useQueryClient } from '@tanstack/vue-query'
import { computed, toValue, type MaybeRefOrGetter } from 'vue'

import type { AccessGrant } from '@/api/types'
import { accessApi, type MyCredentialParams } from '@/features/access/api'

export const accessKeys = {
  all: ['access'] as const,
  mine: (params: MyCredentialParams) => [...accessKeys.all, 'mine', params] as const,
  user: (userId: string) => [...accessKeys.all, 'user', userId] as const,
}

export function useMyCredentialsQuery(params: MaybeRefOrGetter<MyCredentialParams>) {
  return useQuery({
    queryKey: computed(() => accessKeys.mine(toValue(params))),
    queryFn: () => accessApi.mine(toValue(params)),
    placeholderData: keepPreviousData,
  })
}

export function useUserAccessQuery(userId: MaybeRefOrGetter<string>) {
  return useQuery({
    queryKey: computed(() => accessKeys.user(toValue(userId))),
    queryFn: () => accessApi.ofUser(toValue(userId)),
  })
}

/** Grants change what users see and who is listed on client pages. */
function useAccessCache() {
  const queryClient = useQueryClient()
  return (): void => {
    void queryClient.invalidateQueries({ queryKey: accessKeys.all })
    void queryClient.invalidateQueries({ queryKey: ['clients'] })
  }
}

export function useGrantAccess(userId: MaybeRefOrGetter<string>) {
  const refresh = useAccessCache()
  return useMutation({
    mutationFn: (data: AccessGrant) => accessApi.grant(toValue(userId), data),
    onSuccess: refresh,
  })
}

export function useRevokeCredentialAccess(userId: MaybeRefOrGetter<string>) {
  const refresh = useAccessCache()
  return useMutation({
    mutationFn: (credentialId: string) => accessApi.revokeCredential(toValue(userId), credentialId),
    onSuccess: refresh,
  })
}

export function useRevokeClientAccess(userId: MaybeRefOrGetter<string>) {
  const refresh = useAccessCache()
  return useMutation({
    mutationFn: (clientId: string) => accessApi.revokeClient(toValue(userId), clientId),
    onSuccess: refresh,
  })
}
