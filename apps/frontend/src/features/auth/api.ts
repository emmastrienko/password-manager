import { request } from '@/api/http'
import type { AuthResponse, User } from '@/api/types'

const noRefresh = { skipAuthRefresh: true } as const

export const authApi = {
  login: (login: string, password: string) =>
    request<AuthResponse>('/auth/login', {
      method: 'POST',
      body: { login, password },
      ...noRefresh,
    }),

  refresh: () => request<AuthResponse>('/auth/refresh', { method: 'POST', ...noRefresh }),

  logout: () => request<void>('/auth/logout', { method: 'POST', ...noRefresh }),

  me: () => request<User>('/auth/me'),

  changePassword: (currentPassword: string, newPassword: string) =>
    request<AuthResponse>('/auth/change-password', {
      method: 'POST',
      body: { current_password: currentPassword, new_password: newPassword },
    }),
}
