import { keepPreviousData, useMutation, useQuery, useQueryClient } from '@tanstack/vue-query'
import { computed, toValue, type MaybeRefOrGetter } from 'vue'

import { rotationApi, type JobListParams, type TaskListParams } from '@/features/rotation/api'

export const rotationKeys = {
  all: ['rotation'] as const,
  jobs: (params: JobListParams) => [...rotationKeys.all, 'jobs', params] as const,
  job: (jobId: string) => [...rotationKeys.all, 'job', jobId] as const,
  tasks: (params: TaskListParams) => [...rotationKeys.all, 'tasks', params] as const,
  openCount: () => [...rotationKeys.all, 'open-count'] as const,
  preview: (userId: string) => [...rotationKeys.all, 'offboard-preview', userId] as const,
}

export function useJobListQuery(params: MaybeRefOrGetter<JobListParams>) {
  return useQuery({
    queryKey: computed(() => rotationKeys.jobs(toValue(params))),
    queryFn: () => rotationApi.jobs(toValue(params)),
    placeholderData: keepPreviousData,
  })
}

export function useJobQuery(jobId: MaybeRefOrGetter<string>) {
  return useQuery({
    queryKey: computed(() => rotationKeys.job(toValue(jobId))),
    queryFn: () => rotationApi.job(toValue(jobId)),
  })
}

export function useTaskListQuery(params: MaybeRefOrGetter<TaskListParams>) {
  return useQuery({
    queryKey: computed(() => rotationKeys.tasks(toValue(params))),
    queryFn: () => rotationApi.tasks(toValue(params)),
    placeholderData: keepPreviousData,
  })
}

/** Open manual tasks, for the badge in the navigation. */
export function useOpenTaskCount(enabled: MaybeRefOrGetter<boolean>) {
  return useQuery({
    queryKey: rotationKeys.openCount(),
    queryFn: async () => (await rotationApi.tasks({ limit: 1, offset: 0 })).open_total,
    enabled: computed(() => toValue(enabled)),
    staleTime: 30_000,
  })
}

export function useOffboardPreview(userId: MaybeRefOrGetter<string>, enabled: MaybeRefOrGetter<boolean>) {
  return useQuery({
    queryKey: computed(() => rotationKeys.preview(toValue(userId))),
    queryFn: () => rotationApi.offboardPreview(toValue(userId)),
    enabled: computed(() => toValue(enabled)),
    staleTime: 0,
  })
}

/** A rotation changes password statuses, jobs and queues; offboarding also users and access. */
function useRotationCache() {
  const queryClient = useQueryClient()
  return (): void => {
    for (const key of ['rotation', 'credentials', 'sources', 'clients', 'access', 'users']) {
      void queryClient.invalidateQueries({ queryKey: [key] })
    }
  }
}

export function useRotateCredential() {
  const refresh = useRotationCache()
  return useMutation({ mutationFn: rotationApi.rotateCredential, onSuccess: refresh })
}

export function useRotateUser() {
  const refresh = useRotationCache()
  return useMutation({ mutationFn: rotationApi.rotateUser, onSuccess: refresh })
}

export function useRotateSource() {
  const refresh = useRotationCache()
  return useMutation({ mutationFn: rotationApi.rotateSource, onSuccess: refresh })
}

export function useOffboard() {
  const refresh = useRotationCache()
  return useMutation({ mutationFn: rotationApi.offboard, onSuccess: refresh })
}

export function useConfirmTask() {
  const refresh = useRotationCache()
  return useMutation({ mutationFn: rotationApi.confirm, onSuccess: refresh })
}

export function useCancelTask() {
  const refresh = useRotationCache()
  return useMutation({
    mutationFn: ({ taskId, note }: { taskId: string; note: string | null }) =>
      rotationApi.cancel(taskId, note),
    onSuccess: refresh,
  })
}
