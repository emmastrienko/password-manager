/**
 * Thin fetch wrapper for the API.
 *
 * - adds the access token and the CSRF header;
 * - on 401 asks the auth layer to refresh once, then retries the request;
 * - turns error bodies `{ code, message }` into `ApiError`.
 */

export const API_BASE = '/api'

const CSRF_HEADER = 'X-Requested-With'
const CSRF_HEADER_VALUE = 'fetch'

export class ApiError extends Error {
  constructor(
    readonly status: number,
    readonly code: string,
    message: string,
  ) {
    super(message)
    this.name = 'ApiError'
  }
}

export interface AuthHooks {
  getAccessToken: () => string | null
  /** Resolves to true when a new access token is available. */
  refresh: () => Promise<boolean>
  onSessionExpired: () => void
}

let authHooks: AuthHooks | null = null

export function configureAuth(hooks: AuthHooks | null): void {
  authHooks = hooks
}

type Query = Record<string, string | number | boolean | null | undefined>

export interface RequestOptions {
  method?: 'GET' | 'POST' | 'PATCH' | 'PUT' | 'DELETE'
  body?: unknown
  query?: Query
  responseType?: 'json' | 'blob'
  /** Extra request headers, e.g. `If-Match` for optimistic locking. */
  headers?: Record<string, string>
  /** Auth endpoints must not trigger a refresh loop. */
  skipAuthRefresh?: boolean
}

function buildUrl(path: string, query?: Query): string {
  const params = new URLSearchParams()
  for (const [key, value] of Object.entries(query ?? {})) {
    if (value !== undefined && value !== null && value !== '') params.set(key, String(value))
  }
  const search = params.toString()
  return `${API_BASE}${path}${search ? `?${search}` : ''}`
}

async function toApiError(response: Response): Promise<ApiError> {
  try {
    const body: unknown = await response.json()
    if (body && typeof body === 'object') {
      if ('code' in body && typeof body.code === 'string') {
        const message = 'message' in body && typeof body.message === 'string' ? body.message : ''
        return new ApiError(response.status, body.code, message)
      }
      if (response.status === 422 && 'detail' in body) {
        // FastAPI field errors: the first error's `type` doubles as a code (e.g.
        // `password_too_weak` from a field validator); unknown types fall back in the UI.
        const first: unknown = Array.isArray(body.detail) ? body.detail[0] : null
        const type =
          first && typeof first === 'object' && 'type' in first && typeof first.type === 'string'
            ? first.type
            : 'validation_error'
        return new ApiError(422, type, 'Validation error')
      }
    }
  } catch {
    // Not JSON: fall through to a generic error.
  }
  return new ApiError(response.status, 'unknown_error', response.statusText)
}

export async function request<T>(path: string, options: RequestOptions = {}): Promise<T> {
  const {
    method = 'GET',
    body,
    query,
    responseType = 'json',
    headers: extraHeaders,
    skipAuthRefresh = false,
  } = options

  const send = (): Promise<Response> => {
    const headers: Record<string, string> = { ...extraHeaders, [CSRF_HEADER]: CSRF_HEADER_VALUE }
    const token = authHooks?.getAccessToken()
    if (token) headers.Authorization = `Bearer ${token}`

    let payload: BodyInit | undefined
    if (body instanceof FormData) {
      payload = body
    } else if (body !== undefined) {
      headers['Content-Type'] = 'application/json'
      payload = JSON.stringify(body)
    }
    return fetch(buildUrl(path, query), {
      method,
      headers,
      body: payload,
      credentials: 'same-origin',
    })
  }

  let response = await send()

  if (response.status === 401 && !skipAuthRefresh && authHooks) {
    if (await authHooks.refresh()) {
      response = await send()
    }
    if (response.status === 401) {
      authHooks.onSessionExpired()
    }
  }

  if (!response.ok) throw await toApiError(response)
  if (response.status === 204) return undefined as T
  return (responseType === 'blob' ? response.blob() : response.json()) as Promise<T>
}
