import { request } from '@/api/http'
import type { Source, SourceCreate, SourcePage, SourceUpdate } from '@/api/types'

export type SourceListParams = {
  q?: string
  source_id?: string
  limit: number
  offset: number
}

export const sourcesApi = {
  list: (params: SourceListParams) => request<SourcePage>('/sources', { query: params }),

  get: (id: string) => request<Source>(`/sources/${id}`),

  create: (data: SourceCreate) => request<Source>('/sources', { method: 'POST', body: data }),

  update: (id: string, data: SourceUpdate) =>
    request<Source>(`/sources/${id}`, { method: 'PATCH', body: data }),

  remove: (id: string) => request<void>(`/sources/${id}`, { method: 'DELETE' }),

  logo: (id: string) => request<Blob>(`/sources/${id}/logo`, { responseType: 'blob' }),

  uploadLogo: (id: string, file: File) => {
    const body = new FormData()
    body.append('file', file)
    return request<Source>(`/sources/${id}/logo`, { method: 'PUT', body })
  },

  deleteLogo: (id: string) => request<void>(`/sources/${id}/logo`, { method: 'DELETE' }),

  generatePassword: (sourceId: string) =>
    request<{ password: string }>('/passwords/generate', {
      method: 'POST',
      body: { source_id: sourceId },
    }),
}
