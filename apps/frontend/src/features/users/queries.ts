import { keepPreviousData, useMutation, useQuery, useQueryClient } from '@tanstack/vue-query'
import { computed, toValue, type MaybeRefOrGetter } from 'vue'

import type { User, UserCreate, UserUpdate } from '@/api/types'
import { useAuthStore } from '@/features/auth/useAuthStore'
import { usersApi, type UserListParams } from '@/features/users/api'

export const userKeys = {
  all: ['users'] as const,
  lists: () => [...userKeys.all, 'list'] as const,
  list: (params: UserListParams) => [...userKeys.lists(), params] as const,
  detail: (id: string) => [...userKeys.all, 'detail', id] as const,
  photo: (id: string) => [...userKeys.all, 'photo', id] as const,
}

export function useUserListQuery(params: MaybeRefOrGetter<UserListParams>) {
  return useQuery({
    queryKey: computed(() => userKeys.list(toValue(params))),
    queryFn: () => usersApi.list(toValue(params)),
    placeholderData: keepPreviousData,
  })
}

export function useUserQuery(id: MaybeRefOrGetter<string>) {
  return useQuery({
    queryKey: computed(() => userKeys.detail(toValue(id))),
    queryFn: () => usersApi.get(toValue(id)),
  })
}

export function useUserPhotoQuery(user: MaybeRefOrGetter<User>) {
  return useQuery({
    queryKey: computed(() => userKeys.photo(toValue(user).id)),
    queryFn: () => usersApi.photo(toValue(user).id),
    enabled: computed(() => toValue(user).has_photo),
    staleTime: Infinity,
    retry: false,
  })
}

/** Keeps the detail cache, the lists and the signed-in user in sync after a change. */
function useUserCache() {
  const queryClient = useQueryClient()
  const auth = useAuthStore()

  return {
    store(user: User): void {
      queryClient.setQueryData(userKeys.detail(user.id), user)
      auth.setUser(user)
      void queryClient.invalidateQueries({ queryKey: userKeys.lists() })
    },
    refreshPhoto(id: string): void {
      void queryClient.invalidateQueries({ queryKey: userKeys.photo(id) })
    },
    forget(id: string): void {
      queryClient.removeQueries({ queryKey: userKeys.detail(id) })
      queryClient.removeQueries({ queryKey: userKeys.photo(id) })
      void queryClient.invalidateQueries({ queryKey: userKeys.lists() })
    },
  }
}

export function useCreateUser() {
  const cache = useUserCache()
  return useMutation({
    mutationFn: (data: UserCreate) => usersApi.create(data),
    onSuccess: ({ user }) => cache.store(user),
  })
}

export function useUpdateUser(id: MaybeRefOrGetter<string>) {
  const cache = useUserCache()
  return useMutation({
    mutationFn: (data: UserUpdate) => usersApi.update(toValue(id), data),
    onSuccess: (user) => cache.store(user),
  })
}

export function useDeleteUser(id: MaybeRefOrGetter<string>) {
  const cache = useUserCache()
  return useMutation({
    mutationFn: () => usersApi.remove(toValue(id)),
    onSuccess: () => cache.forget(toValue(id)),
  })
}

export function useResetPassword(id: MaybeRefOrGetter<string>) {
  return useMutation({ mutationFn: () => usersApi.resetPassword(toValue(id)) })
}

export function useUploadPhoto(id: MaybeRefOrGetter<string>) {
  const cache = useUserCache()
  return useMutation({
    mutationFn: (file: File) => usersApi.uploadPhoto(toValue(id), file),
    onSuccess: (user) => {
      cache.store(user)
      cache.refreshPhoto(user.id)
    },
  })
}

export function useDeletePhoto(id: MaybeRefOrGetter<string>) {
  const queryClient = useQueryClient()
  const cache = useUserCache()
  return useMutation({
    mutationFn: () => usersApi.deletePhoto(toValue(id)),
    onSuccess: () => {
      const user = queryClient.getQueryData<User>(userKeys.detail(toValue(id)))
      if (user) cache.store({ ...user, has_photo: false })
      queryClient.removeQueries({ queryKey: userKeys.photo(toValue(id)) })
    },
  })
}
