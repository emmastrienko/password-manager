import { request } from '@/api/http'
import type { Client, ClientCreate, ClientGrantee, ClientPage, ClientUpdate } from '@/api/types'

export type ClientListParams = {
  q?: string
  limit: number
  offset: number
}

export const clientsApi = {
  list: (params: ClientListParams) => request<ClientPage>('/clients', { query: params }),

  get: (id: string) => request<Client>(`/clients/${id}`),

  create: (data: ClientCreate) => request<Client>('/clients', { method: 'POST', body: data }),

  update: (id: string, data: ClientUpdate) =>
    request<Client>(`/clients/${id}`, { method: 'PATCH', body: data }),

  remove: (id: string) => request<void>(`/clients/${id}`, { method: 'DELETE' }),

  /** Users who have access to the whole client. */
  grantees: (id: string) => request<ClientGrantee[]>(`/clients/${id}/access`),
}
