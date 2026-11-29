<script setup lang="ts">
import { BriefcaseBusiness, KeyRound, LogOut, RefreshCw, Users } from '@lucide/vue'
import { useQueryClient } from '@tanstack/vue-query'
import { computed, nextTick, onBeforeUnmount, onMounted, ref, watch, type ComponentPublicInstance } from 'vue'
import { useI18n } from 'vue-i18n'
import { RouterLink, RouterView, useRoute, useRouter } from 'vue-router'

import BrandLockup from '@/components/BrandLockup.vue'
import { useAuthStore } from '@/features/auth/useAuthStore'
import { useIdleLogout } from '@/features/auth/useIdleLogout'
import { useOpenTaskCount } from '@/features/rotation/queries'
import UserAvatar from '@/features/users/UserAvatar.vue'

const { t } = useI18n()
const route = useRoute()
const router = useRouter()
const auth = useAuthStore()
const queryClient = useQueryClient()

useIdleLogout()

const navItems = computed(() =>
  [
    { name: 'sources', label: 'nav.sources', icon: KeyRound, adminOnly: false },
    { name: 'clients', label: 'nav.clients', icon: BriefcaseBusiness, adminOnly: true },
    { name: 'users', label: 'nav.users', icon: Users, adminOnly: true },
    { name: 'rotation', label: 'nav.rotation', icon: RefreshCw, adminOnly: true },
  ].filter((item) => !item.adminOnly || auth.isAdmin),
)

// Password changes waiting for an admin, shown next to the menu item.
const { data: openTasks } = useOpenTaskCount(() => auth.isAdmin)

/** The section of the current page: `/sources/…` keeps "Паролі" highlighted. */
const activeName = computed(
  () =>
    navItems.value.find(
      (item) => route.path === `/${item.name}` || route.path.startsWith(`/${item.name}/`),
    )?.name,
)

// ---- The curved bump: follows the centre of the active link, animated in CSS ----
const nav = ref<HTMLElement | null>(null)
const links = new Map<string, HTMLElement>()
const activeCenter = ref<{ x: number; y: number } | null>(null)
// No slide on first paint: the bump appears in place, then animates on changes.
const bumpReady = ref(false)

function setLink(name: string, element: Element | ComponentPublicInstance | null): void {
  const node = element && '$el' in element ? (element.$el as HTMLElement) : (element as HTMLElement | null)
  if (node) links.set(name, node)
  else links.delete(name)
}

function measure(): void {
  const link = activeName.value ? links.get(activeName.value) : undefined
  activeCenter.value = link
    ? { x: link.offsetLeft + link.offsetWidth / 2, y: link.offsetTop + link.offsetHeight / 2 }
    : null
}

const bumpStyle = computed(() =>
  activeCenter.value
    ? { '--bump-x': `${activeCenter.value.x}px`, '--bump-y': `${activeCenter.value.y}px` }
    : undefined,
)

watch([activeName, () => navItems.value.length], () => nextTick(measure))

let resizeObserver: ResizeObserver | undefined
onMounted(() => {
  measure()
  requestAnimationFrame(() => {
    bumpReady.value = true
  })
  // Layout switches (desktop ↔ mobile) and font loading move the links.
  if (typeof ResizeObserver !== 'undefined' && nav.value) {
    resizeObserver = new ResizeObserver(measure)
    resizeObserver.observe(nav.value)
  }
})
onBeforeUnmount(() => resizeObserver?.disconnect())

async function logout(): Promise<void> {
  await auth.logout().catch(() => undefined) // signed out locally even if the request fails
  queryClient.clear()
  await router.replace({ name: 'login' })
}
</script>

<template>
  <div class="app-layout-sidebar">
    <aside class="app-layout-sidebar__aside">
      <div class="app-layout-sidebar__brand">
        <BrandLockup />
      </div>

      <nav
        ref="nav"
        class="app-layout-sidebar__nav"
        :aria-label="t('nav.label')"
      >
        <!-- The content panel "reaching into" the sidebar at the active item. -->
        <svg
          v-if="activeCenter"
          :class="['app-layout-sidebar__bump', { 'app-layout-sidebar__bump--ready': bumpReady }]"
          :style="bumpStyle"
          width="22"
          height="120"
          viewBox="0 0 22 120"
          aria-hidden="true"
          focusable="false"
        >
          <path d="M22 0 C22 30 0 35 0 60 C0 85 22 90 22 120 Z" />
        </svg>
        <RouterLink
          v-for="item in navItems"
          :key="item.name"
          :ref="(element) => setLink(item.name, element)"
          :to="{ name: item.name }"
          :class="['app-layout-sidebar__link', { 'app-layout-sidebar__link--active': item.name === activeName }]"
          :aria-current="item.name === activeName ? 'page' : undefined"
        >
          <span class="app-layout-sidebar__icon">
            <component
              :is="item.icon"
              :size="18"
              aria-hidden="true"
            />
          </span>
          <span class="app-layout-sidebar__label">{{ t(item.label) }}</span>
          <span
            v-if="item.name === 'rotation' && openTasks"
            class="app-layout-sidebar__count"
            :aria-label="t('nav.openTasks', { count: openTasks })"
          >{{ openTasks }}</span>
        </RouterLink>
      </nav>

      <div class="app-layout-sidebar__footer">
        <div
          v-if="auth.user"
          class="app-layout-sidebar__user"
        >
          <UserAvatar
            :user="auth.user"
            class="app-layout-sidebar__avatar"
            aria-hidden="true"
          />
          <p class="app-layout-sidebar__identity">
            <span class="visually-hidden">{{ t('nav.currentUser') }}</span>
            <span class="app-layout-sidebar__name">{{ auth.user.full_name }}</span>
            <span class="app-layout-sidebar__role">{{ t(`users.role.${auth.user.role}`) }}</span>
          </p>
        </div>
        <button
          type="button"
          class="app-layout-sidebar__logout"
          :aria-label="t('nav.logout')"
          :title="t('nav.logout')"
          @click="logout"
        >
          <LogOut
            :size="16"
            aria-hidden="true"
          />
        </button>
      </div>
    </aside>

    <main class="app-layout-sidebar__panel">
      <!--
        Keyed by path: a new page plays its entrance, while filters (query changes) don't.
        Each top-level block of the page comes in one after another (see .app-layout-sidebar__page).
      -->
      <RouterView v-slot="{ Component, route: current }">
        <div
          :key="current.path"
          class="app-layout-sidebar__page"
        >
          <component :is="Component" />
        </div>
      </RouterView>
    </main>
  </div>
</template>

<style scoped>
/* ================= Desktop: sidebar with a curved bump on the active item ================= */

.app-layout-sidebar {
  --nav-ease: cubic-bezier(0.65, 0, 0.35, 1);
  --nav-muted: #8a8a93;
  --nav-hover: #c9c9d1;
  --nav-circle: #1c1c20;
  --nav-active-icon: #111113;

  display: flex;
  height: 100%;
  background: var(--color-shell);
}

.app-layout-sidebar__aside {
  display: flex;
  flex-direction: column;
  flex: 0 0 var(--sidebar-width);
  min-width: 0;
  padding-bottom: var(--space-5);
}

.app-layout-sidebar__brand {
  --brand-logo-width: 120px;
  --brand-logo-height: auto;
  --product-badge-size: 0.85;

  padding: 28px 24px;
}

/* Spans the sidebar's full width, so the bump can sit on its right edge. */
.app-layout-sidebar__nav {
  position: relative;
  display: flex;
  flex-direction: column;
  gap: 6px;
  padding: 0 16px;
}

.app-layout-sidebar__bump {
  position: absolute;
  top: 0;
  right: -1px;
  fill: var(--color-panel);
  transform: translateY(calc(var(--bump-y) - 60px));
  pointer-events: none;
}

.app-layout-sidebar__bump--ready {
  transition: transform 0.4s var(--nav-ease);
}

.app-layout-sidebar__link {
  display: flex;
  align-items: center;
  gap: 12px;
  height: 48px;
  color: var(--nav-muted);
  font-size: 14px;
  font-weight: 500;
  text-decoration: none;
  transition: color 0.2s ease;
}

.app-layout-sidebar__link:hover {
  color: var(--nav-hover);
}

.app-layout-sidebar__link:focus-visible {
  outline: var(--focus-ring-on-dark);
  outline-offset: 2px;
  border-radius: var(--radius-pill);
}

.app-layout-sidebar__icon {
  display: inline-grid;
  flex-shrink: 0;
  place-items: center;
  width: 36px;
  height: 36px;
  border-radius: 50%;
  background: var(--nav-circle);
  transition:
    color 0.2s ease,
    background-color 0.2s ease,
    transform 0.4s var(--nav-ease);
}

.app-layout-sidebar__link--active,
.app-layout-sidebar__link--active:hover {
  color: #fff;
  font-weight: 600;
}

.app-layout-sidebar__link--active .app-layout-sidebar__icon {
  background: #fff;
  color: var(--nav-active-icon);
}

.app-layout-sidebar__label {
  min-width: 0;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

/* Right after the label, clear of the curved bump on the sidebar's edge. */
.app-layout-sidebar__count {
  flex-shrink: 0;
  min-width: 22px;
  padding: 0 var(--space-2);
  border-radius: var(--radius-pill);
  background: var(--color-amber-bg);
  color: var(--color-amber-text);
  font-size: var(--text-small);
  font-weight: 600;
  line-height: 22px;
  text-align: center;
}

.app-layout-sidebar__footer {
  display: flex;
  align-items: center;
  gap: 12px;
  margin-top: auto;
  padding: 0 16px;
}

.app-layout-sidebar__user {
  display: flex;
  flex: 1;
  align-items: center;
  gap: 12px;
  min-width: 0;
}

/* The photo, or initials on a pink circle when there is none. */
.app-layout-sidebar__user .app-layout-sidebar__avatar {
  display: inline-grid;
  flex-shrink: 0;
  place-items: center;
  width: 36px;
  height: 36px;
  border-radius: 50%;
  background: #fbd5e3;
  color: #9d174d;
  font-size: 14px;
  font-weight: 600;
}

.app-layout-sidebar__identity {
  display: flex;
  flex-direction: column;
  min-width: 0;
  margin: 0;
}

.app-layout-sidebar__name,
.app-layout-sidebar__role {
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.app-layout-sidebar__name {
  color: #fff;
  font-size: 14px;
  font-weight: 600;
}

.app-layout-sidebar__role {
  color: var(--nav-muted);
  font-size: 12px;
}

.app-layout-sidebar__logout {
  display: inline-grid;
  flex-shrink: 0;
  place-items: center;
  width: 36px;
  height: 36px;
  margin-left: auto;
  padding: 0;
  border: 0;
  border-radius: 50%;
  background: var(--nav-circle);
  color: var(--nav-muted);
  cursor: pointer;
  transition: color 0.2s ease;
}

.app-layout-sidebar__logout:hover {
  color: var(--nav-hover);
}

.app-layout-sidebar__logout:focus-visible {
  outline: var(--focus-ring-on-dark);
  outline-offset: 2px;
}

.app-layout-sidebar__panel {
  flex: 1;
  min-width: 0;
  overflow-y: auto;
  padding: var(--space-6) var(--space-7);
  background: var(--color-panel);
  border-radius: var(--radius-panel) 0 0 var(--radius-panel);
}

/* ================= Mobile: curved bottom navigation bar ================= */

@media (max-width: 768px) {
  .app-layout-sidebar {
    --bottom-nav-height: 68px;

    flex-direction: column;
  }

  /* Top bar: logo and the user block; navigation moves to the bottom. */
  .app-layout-sidebar__aside {
    flex: none;
    flex-direction: row;
    align-items: center;
    padding: var(--space-3) var(--space-4);
  }

  .app-layout-sidebar__brand {
    --brand-logo-width: 96px;

    padding: 0;
  }

  .app-layout-sidebar__footer {
    margin: 0 0 0 auto;
    padding: 0;
  }

  .app-layout-sidebar__identity {
    display: none;
  }

  .app-layout-sidebar__nav {
    position: fixed;
    right: 0;
    bottom: 0;
    left: 0;
    z-index: 30; /* above the page, below dialogs and dropdowns */
    flex-direction: row;
    gap: 0;
    height: calc(var(--bottom-nav-height) + env(safe-area-inset-bottom));
    padding: 0 0 env(safe-area-inset-bottom);
    border-radius: var(--radius-card) var(--radius-card) 0 0;
    background: var(--color-shell);
    box-shadow: 0 -8px 24px rgb(14 14 16 / 18%);
  }

  /* The same bump, turned to hang from the bar's top edge over the active item. */
  .app-layout-sidebar__bump {
    top: -50px;
    right: auto;
    left: 0;
    transform: translateX(calc(var(--bump-x) - 11px)) rotate(-90deg);
  }

  .app-layout-sidebar__link {
    position: relative;
    flex: 1 1 0;
    flex-direction: column;
    justify-content: center;
    gap: 4px;
    min-width: 0;
    height: var(--bottom-nav-height);
    padding: 0 var(--space-1);
    font-size: 11px;
  }

  .app-layout-sidebar__icon {
    width: 32px;
    height: 32px;
  }

  /* The active circle drops into the bump. */
  .app-layout-sidebar__link--active .app-layout-sidebar__icon {
    box-shadow: 0 4px 10px rgb(14 14 16 / 25%);
    transform: translateY(-6px);
  }

  .app-layout-sidebar__link--active .app-layout-sidebar__label {
    transform: translateY(-4px);
  }

  .app-layout-sidebar__count {
    position: absolute;
    top: 6px;
    left: calc(50% + 6px);
    min-width: 18px;
    margin: 0;
    padding: 0 4px;
    font-size: 10px;
    line-height: 18px;
  }

  .app-layout-sidebar__panel {
    padding: var(--space-5) var(--space-4)
      calc(var(--bottom-nav-height) + var(--space-6) + env(safe-area-inset-bottom));
    border-radius: var(--radius-panel) var(--radius-panel) 0 0;
  }
}

/* ================= Page entrance: fade, rise and settle, block by block ================= */

/*
 * `backwards` applies the first frame during each block's delay and leaves nothing behind
 * afterwards: a lingering transform would trap fixed and sticky elements inside the page.
 */
.app-layout-sidebar__page > * {
  animation: app-layout-sidebar-enter 0.5s cubic-bezier(0.22, 1, 0.36, 1) backwards;
}

.app-layout-sidebar__page > :nth-child(2) {
  animation-delay: 60ms;
}

.app-layout-sidebar__page > :nth-child(3) {
  animation-delay: 120ms;
}

.app-layout-sidebar__page > :nth-child(4) {
  animation-delay: 180ms;
}

.app-layout-sidebar__page > :nth-child(5) {
  animation-delay: 240ms;
}

.app-layout-sidebar__page > :nth-child(n + 6) {
  animation-delay: 300ms;
}

@keyframes app-layout-sidebar-enter {
  from {
    opacity: 0;
    transform: translateY(12px) scale(0.98);
  }
}

@media (prefers-reduced-motion: reduce) {
  .app-layout-sidebar__page > * {
    animation: none;
  }
}

@media (prefers-reduced-motion: reduce) {
  .app-layout-sidebar__bump--ready,
  .app-layout-sidebar__link,
  .app-layout-sidebar__icon,
  .app-layout-sidebar__logout {
    transition: none;
  }
}
</style>
