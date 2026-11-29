import { request } from '@/api/http'
import type {
  OffboardPreview,
  RotationJobDetail,
  RotationJobPage,
  RotationJobStatus,
  RotationTask,
  RotationTaskPage,
  RotationTaskStatus,
  RotationTrigger,
} from '@/api/types'

export type JobListParams = {
  trigger?: RotationTrigger
  status?: RotationJobStatus
  limit: number
  offset: number
}

export type TaskListParams = {
  status?: RotationTaskStatus
  q?: string
  limit: number
  offset: number
}

export const rotationApi = {
  rotateCredential: (credentialId: string) =>
    request<RotationJobDetail>(`/credentials/${credentialId}/rotate`, { method: 'POST' }),

  rotateUser: (userId: string) =>
    request<RotationJobDetail>(`/users/${userId}/rotate`, { method: 'POST' }),

  rotateSource: (sourceId: string) =>
    request<RotationJobDetail>(`/sources/${sourceId}/rotate`, { method: 'POST' }),

  offboardPreview: (userId: string) => request<OffboardPreview>(`/users/${userId}/offboard`),

  offboard: (userId: string) =>
    request<RotationJobDetail>(`/users/${userId}/offboard`, { method: 'POST' }),

  jobs: (params: JobListParams) => request<RotationJobPage>('/rotation/jobs', { query: params }),

  job: (jobId: string) => request<RotationJobDetail>(`/rotation/jobs/${jobId}`),

  tasks: (params: TaskListParams) =>
    request<RotationTaskPage>('/rotation/tasks', { query: params }),

  revealPending: async (taskId: string) =>
    (await request<{ password: string }>(`/rotation/tasks/${taskId}/reveal`, { method: 'POST' }))
      .password,

  confirm: (taskId: string) =>
    request<RotationTask>(`/rotation/tasks/${taskId}/confirm`, { method: 'POST' }),

  cancel: (taskId: string, note: string | null) =>
    request<RotationTask>(`/rotation/tasks/${taskId}/cancel`, {
      method: 'POST',
      body: { note },
    }),
}
