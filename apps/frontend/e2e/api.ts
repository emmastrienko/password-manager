import { expect, type APIRequestContext } from '@playwright/test'

/** Test data is created through the API, the way an admin would, so each run is isolated. */

export const ADMIN_LOGIN = process.env.E2E_ADMIN_LOGIN ?? 'demo.admin'
export const ADMIN_PASSWORD = process.env.E2E_ADMIN_PASSWORD ?? 'demo-password-2026'
// Unrelated words, so the password rules do not reject it for containing the login.
export const EMPLOYEE_PASSWORD = 'Quartz-Lantern-Ferry-82!'

const HEADERS = { 'X-Requested-With': 'XMLHttpRequest' }

export class AdminApi {
  private constructor(
    private readonly request: APIRequestContext,
    private readonly token: string,
  ) {}

  static async signIn(request: APIRequestContext): Promise<AdminApi> {
    const response = await request.post('/api/auth/login', {
      headers: HEADERS,
      data: { login: ADMIN_LOGIN, password: ADMIN_PASSWORD },
    })
    expect(response.ok(), await response.text()).toBe(true)
    return new AdminApi(request, (await response.json()).access_token)
  }

  private async call<T>(method: string, path: string, data?: unknown): Promise<T> {
    const response = await this.request.fetch(`/api${path}`, {
      method,
      data,
      headers: { ...HEADERS, Authorization: `Bearer ${this.token}` },
    })
    expect(response.ok(), `${method} ${path}: ${await response.text()}`).toBe(true)
    return (response.status() === 204 ? undefined : await response.json()) as T
  }

  createUser(login: string, fullName: string) {
    return this.call<{ user: { id: string }; temporary_password: string }>('POST', '/users', {
      login,
      full_name: fullName,
      role: 'user',
    })
  }

  createSource(name: string) {
    return this.call<{ id: string }>('POST', '/sources', { name, url: 'https://example.com' })
  }

  createClient(fullName: string) {
    return this.call<{ id: string }>('POST', '/clients', { full_name: fullName })
  }

  createCredential(sourceId: string, login: string, password: string, clientId?: string) {
    return this.call<{ id: string }>('POST', `/sources/${sourceId}/credentials`, {
      login,
      password,
      client_id: clientId ?? null,
    })
  }

  grant(userId: string, ids: { credential_ids?: string[]; client_ids?: string[] }) {
    return this.call('POST', `/users/${userId}/access`, ids)
  }

  deleteUser(userId: string) {
    return this.call('DELETE', `/users/${userId}`)
  }

  deleteSource(sourceId: string) {
    return this.call('DELETE', `/sources/${sourceId}`)
  }

  deleteClient(clientId: string) {
    return this.call('DELETE', `/clients/${clientId}`)
  }
}

/** A short random suffix, so names never collide with earlier runs. */
export const uniqueSuffix = (): string => Math.random().toString(36).slice(2, 8)
