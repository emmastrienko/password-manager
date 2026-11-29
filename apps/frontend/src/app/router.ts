import { createRouter, createWebHistory, type RouteRecordRaw } from 'vue-router'

import AppLayoutSidebar from '@/layouts/AppLayoutSidebar.vue'
import AuthLayout from '@/layouts/AuthLayout.vue'

declare module 'vue-router' {
  interface RouteMeta {
    /** Reachable without a session. */
    public?: boolean
    /** Reachable only by admins. */
    adminOnly?: boolean
  }
}

export const routes: RouteRecordRaw[] = [
  {
    path: '/',
    component: AuthLayout,
    children: [
      {
        path: 'login',
        name: 'login',
        meta: { public: true },
        component: () => import('@/features/auth/LoginPage.vue'),
      },
      {
        path: 'change-password',
        name: 'change-password',
        component: () => import('@/features/auth/ChangePasswordPage.vue'),
      },
    ],
  },
  {
    path: '/',
    component: AppLayoutSidebar,
    children: [
      { path: '', name: 'home', redirect: { name: 'sources' } },
      {
        path: 'sources',
        name: 'sources',
        component: () => import('@/features/sources/SourceListPage.vue'),
      },
      {
        path: 'sources/:sourceId',
        name: 'source-detail',
        meta: { adminOnly: true },
        props: true,
        component: () => import('@/features/sources/SourceDetailPage.vue'),
      },
      {
        path: 'clients',
        name: 'clients',
        meta: { adminOnly: true },
        component: () => import('@/features/clients/ClientListPage.vue'),
      },
      {
        path: 'clients/:clientId',
        name: 'client-detail',
        meta: { adminOnly: true },
        props: true,
        component: () => import('@/features/clients/ClientDetailPage.vue'),
      },
      {
        path: 'users',
        name: 'users',
        meta: { adminOnly: true },
        component: () => import('@/features/users/UserListPage.vue'),
      },
      {
        path: 'users/:userId',
        name: 'user-detail',
        meta: { adminOnly: true },
        props: true,
        component: () => import('@/features/users/UserDetailPage.vue'),
      },
      {
        path: 'rotation',
        name: 'rotation',
        meta: { adminOnly: true },
        component: () => import('@/features/rotation/RotationQueuePage.vue'),
      },
      {
        path: 'rotation/jobs/:jobId',
        name: 'rotation-job',
        meta: { adminOnly: true },
        props: true,
        component: () => import('@/features/rotation/RotationJobPage.vue'),
      },
      {
        path: ':pathMatch(.*)*',
        name: 'not-found',
        component: () => import('@/layouts/NotFoundPage.vue'),
      },
    ],
  },
]

export function createAppRouter() {
  return createRouter({
    history: createWebHistory(import.meta.env.BASE_URL),
    routes,
  })
}
