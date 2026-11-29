import { request } from '@/api/http'
import type {
  Credential,
  CredentialCreate,
  CredentialGrantee,
  CredentialPage,
  CredentialSecrets,
  CredentialUpdate,
  RevealPurpose,
  SourceCredentialPage,
} from '@/api/types'

export type CredentialListParams = {
  q?: string
  /** Only the passwords this person can see. */
  user_id?: string
  limit: number
  offset: number
}

export type CredentialSearchParams = {
  q?: string
  source_id?: string
  client_id?: string
  limit: number
  offset: number
}

export const credentialsApi = {
  search: (params: CredentialSearchParams) =>
    request<CredentialPage>('/credentials', { query: params }),

  list: (sourceId: string, params: CredentialListParams) =>
    request<SourceCredentialPage>(`/sources/${sourceId}/credentials`, { query: params }),

  create: (sourceId: string, data: CredentialCreate) =>
    request<Credential>(`/sources/${sourceId}/credentials`, { method: 'POST', body: data }),

  /** `version` is the one the edit was based on; the server refuses stale edits (409). */
  update: (id: string, version: number, data: CredentialUpdate) =>
    request<Credential>(`/credentials/${id}`, {
      method: 'PATCH',
      body: data,
      headers: { 'If-Match': `"${version}"` },
    }),

  remove: (id: string) => request<void>(`/credentials/${id}`, { method: 'DELETE' }),

  /** Who can see the password: directly, through its client, or both. */
  grantees: (id: string) => request<CredentialGrantee[]>(`/credentials/${id}/access`),

  /** Decrypts the password and comment. Audited on the server, with the purpose; never cached here. */
  reveal: (id: string, purpose: RevealPurpose = 'view') =>
    request<CredentialSecrets>(`/credentials/${id}/reveal?purpose=${purpose}`, { method: 'POST' }),
}
