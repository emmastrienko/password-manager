import { QueryClient, VueQueryPlugin } from '@tanstack/vue-query'
import { flushPromises, mount } from '@vue/test-utils'
import { createPinia, setActivePinia } from 'pinia'
import { vi } from 'vitest'
import { createMemoryHistory, createRouter } from 'vue-router'

import type { Client, Credential, Source, User } from '@/api/types'
import App from '@/app/App.vue'
import { i18n } from '@/app/i18n'
import { routes } from '@/app/router'
import { installAuth } from '@/features/auth/setup'
import { useAuthStore } from '@/features/auth/useAuthStore'

export function makeUser(overrides: Partial<User> = {}): User {
  return {
    id: '00000000-0000-7000-8000-000000000001',
    login: 'admin',
    full_name: 'Олена Коваль',
    phone: null,
    role: 'admin',
    status: 'active',
    must_change_password: false,
    last_login_at: null,
    created_at: '2026-11-01T09:00:00Z',
    has_photo: false,
    ...overrides,
  }
}

export const SOURCE_ID = '00000000-0000-7000-8000-0000000000a1'
export const CREDENTIAL_ID = '00000000-0000-7000-8000-0000000000c1'
export const CLIENT_ID = '00000000-0000-7000-8000-0000000000d1'

export function makeSource(overrides: Partial<Source> = {}): Source {
  return {
    id: SOURCE_ID,
    name: 'Google Workspace',
    url: 'https://www.workspace.google.com',
    password_policy: null,
    credential_count: 1,
    created_at: '2026-11-01T09:00:00Z',
    has_logo: false,
    ...overrides,
  }
}

export function makeClient(overrides: Partial<Client> = {}): Client {
  return {
    id: CLIENT_ID,
    full_name: 'ТОВ «Сонячна ферма»',
    phone: '+380442001010',
    credential_count: 2,
    source_count: 1,
    created_at: '2026-11-01T09:00:00Z',
    ...overrides,
  }
}

export function makeCredential(overrides: Partial<Credential> = {}): Credential {
  return {
    id: CREDENTIAL_ID,
    source_id: SOURCE_ID,
    source: { id: SOURCE_ID, name: 'Google Workspace', has_logo: false },
    client: null,
    login: 'office@demo-company.ua',
    status: 'active',
    version: 3,
    password_changed_at: '2026-11-20T10:00:00Z',
    created_at: '2026-11-01T09:00:00Z',
    updated_at: '2026-11-20T10:00:00Z',
    has_comment: false,
    ...overrides,
  }
}

/** A `Page` response body with the given items. */
export const page = <T>(items: T[], extra: object = {}) =>
  jsonResponse({ items, total: items.length, limit: 50, offset: 0, ...extra })

export function jsonResponse(body: unknown, status = 200): Response {
  return new Response(status === 204 ? null : JSON.stringify(body), {
    status,
    headers: { 'Content-Type': 'application/json' },
  })
}

/** `GET /api/sources` with no sources: the landing page after sign-in. */
export const emptySources = () =>
  jsonResponse({ items: [], total: 0, limit: 50, offset: 0, credential_total: 0 })

type Handler = (url: URL, init: RequestInit) => Response | Promise<Response>

/**
 * Stubs `fetch` with "METHOD /path" handlers. Unmatched calls fail loudly so a test
 * never silently depends on a network request it did not declare.
 */
/** Requests every admin page makes (the navigation badge); tests may override them. */
const DEFAULT_HANDLERS: Record<string, Handler> = {
  'GET /api/rotation/tasks': () =>
    jsonResponse({ items: [], total: 0, limit: 1, offset: 0, open_total: 0 }),
}

export function mockApi(handlers: Record<string, Handler>) {
  const fetchMock = vi.fn(async (input: RequestInfo | URL, init: RequestInit = {}) => {
    const url = new URL(String(input), 'http://localhost')
    const key = `${init.method ?? 'GET'} ${url.pathname}`
    const handler = handlers[key] ?? DEFAULT_HANDLERS[key]
    if (!handler) throw new Error(`Unexpected request: ${key}`)
    return handler(url, init)
  })
  vi.stubGlobal('fetch', fetchMock)
  return fetchMock
}

/** The URL of the first request to `pathname`, to check the query it was sent with. */
export function requestUrl(fetchMock: ReturnType<typeof mockApi>, pathname: string): URL {
  const urls = fetchMock.mock.calls.map(([input]) => new URL(String(input), 'http://localhost'))
  const found = urls.find((url) => url.pathname === pathname)
  if (!found) throw new Error(`No request to ${pathname}`)
  return found
}

/** Mounts the whole app at `path`, optionally signed in as `user`. */
export async function mountApp(path: string, { user }: { user?: User } = {}) {
  const pinia = createPinia()
  setActivePinia(pinia)
  const auth = useAuthStore()
  if (user) {
    auth.user = user
    auth.accessToken = 'test-token'
  }
  auth.initialized = true

  const router = createRouter({ history: createMemoryHistory(), routes })
  installAuth(router)
  await router.push(path)
  await router.isReady()

  const queryClient = new QueryClient({ defaultOptions: { queries: { retry: false } } })
  const wrapper = mount(App, {
    attachTo: document.body,
    global: { plugins: [pinia, router, i18n, [VueQueryPlugin, { queryClient }]] },
  })
  await flushPromises()
  return { wrapper, router, auth }
}
