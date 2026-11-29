import { request } from '@/api/http'
import type {
  TemporaryPassword,
  User,
  UserCreate,
  UserCreated,
  UserPage,
  UserRole,
  UserStatus,
  UserUpdate,
} from '@/api/types'

export type UserListParams = {
  q?: string
  status?: UserStatus
  role?: UserRole
  /** People who can see a password of this client / source. */
  client_id?: string
  source_id?: string
  limit: number
  offset: number
}

export const usersApi = {
  list: (params: UserListParams) => request<UserPage>('/users', { query: params }),

  get: (id: string) => request<User>(`/users/${id}`),

  create: (data: UserCreate) => request<UserCreated>('/users', { method: 'POST', body: data }),

  update: (id: string, data: UserUpdate) =>
    request<User>(`/users/${id}`, { method: 'PATCH', body: data }),

  remove: (id: string) => request<void>(`/users/${id}`, { method: 'DELETE' }),

  resetPassword: (id: string) =>
    request<TemporaryPassword>(`/users/${id}/reset-password`, { method: 'POST' }),

  photo: (id: string) => request<Blob>(`/users/${id}/photo`, { responseType: 'blob' }),

  uploadPhoto: (id: string, file: File) => {
    const body = new FormData()
    body.append('file', file)
    return request<User>(`/users/${id}/photo`, { method: 'PUT', body })
  },

  deletePhoto: (id: string) => request<void>(`/users/${id}/photo`, { method: 'DELETE' }),
}
