import { request } from '@/api/http'
import type {
  AccessGrant,
  GrantResult,
  MyCredentialPage,
  RevokeResult,
  UserAccess,
} from '@/api/types'

export type MyCredentialParams = {
  q?: string
  source_id?: string
  limit: number
  offset: number
}

export const accessApi = {
  /** The signed-in user's passwords: granted directly or through clients. */
  mine: (params: MyCredentialParams) =>
    request<MyCredentialPage>('/me/credentials', { query: params }),

  /** What a user can see and why (admin). */
  ofUser: (userId: string) => request<UserAccess>(`/users/${userId}/access`),

  grant: (userId: string, data: AccessGrant) =>
    request<GrantResult>(`/users/${userId}/access`, { method: 'POST', body: data }),

  revokeCredential: (userId: string, credentialId: string) =>
    request<RevokeResult>(`/users/${userId}/access/credentials/${credentialId}`, {
      method: 'DELETE',
    }),

  revokeClient: (userId: string, clientId: string) =>
    request<void>(`/users/${userId}/access/clients/${clientId}`, { method: 'DELETE' }),
}
