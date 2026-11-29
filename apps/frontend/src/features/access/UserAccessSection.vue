<script setup lang="ts">
import { MessageSquareText, Plus, X } from '@lucide/vue'
import { computed, ref } from 'vue'
import { useI18n } from 'vue-i18n'
import { RouterLink, useRouter } from 'vue-router'

import type { AccessibleCredential, ClientGrant, Credential, User } from '@/api/types'
import BaseBadge from '@/components/BaseBadge.vue'
import BaseButton from '@/components/BaseButton.vue'
import BaseComboboxSelect from '@/components/BaseComboboxSelect.vue'
import BaseConfirmDialog from '@/components/BaseConfirmDialog.vue'
import BaseEmptyState from '@/components/BaseEmptyState.vue'
import BaseIconButton from '@/components/BaseIconButton.vue'
import BaseSearchInput from '@/components/BaseSearchInput.vue'
import { useErrorMessage } from '@/composables/useErrorMessage'
import { useToastStore } from '@/composables/useToastStore'
import GrantAccessDialog from '@/features/access/GrantAccessDialog.vue'
import {
  useRevokeClientAccess,
  useRevokeCredentialAccess,
  useUserAccessQuery,
} from '@/features/access/queries'
import CredentialCommentDialog from '@/features/credentials/CredentialCommentDialog.vue'
import CredentialSecret from '@/features/credentials/CredentialSecret.vue'
import SourceLogo from '@/features/sources/SourceLogo.vue'

/**
 * ТЗ 8.2, the user's "Паролі": what they can see and why (US-15), searchable and
 * filterable by source, with the password and comment of each, and revoke actions
 * (US-16). Revoking suggests changing the password: they may have seen it.
 */
const { user } = defineProps<{ user: User }>()

const { t } = useI18n()
const router = useRouter()
const toast = useToastStore()
const errorMessage = useErrorMessage()

const { data: access, isPending, isError, error, refetch } = useUserAccessQuery(() => user.id)
const canGrant = computed(() => user.status !== 'offboarded')

const grantOpen = ref(false)

// ---- Search and source filter: the whole list is loaded, so they work in place ----
const search = ref('')
const sourceId = ref('')
const isFiltered = computed(() => search.value.trim() !== '' || sourceId.value !== '')
const sourceOptions = computed(() => {
  const seen = new Map<string, string>()
  for (const entry of access.value?.credentials ?? []) {
    seen.set(entry.credential.source_id, entry.credential.source.name)
  }
  return [
    { value: '', label: t('sources.allSources') },
    ...[...seen].map(([value, label]) => ({ value, label })).sort((a, b) => a.label.localeCompare(b.label, 'uk')),
  ]
})
const shownCredentials = computed(() => {
  const needle = search.value.trim().toLowerCase()
  return (access.value?.credentials ?? []).filter((entry) => {
    if (sourceId.value && entry.credential.source_id !== sourceId.value) return false
    if (!needle) return true
    return [
      entry.credential.source.name,
      entry.credential.login,
      entry.credential.client?.full_name ?? '',
      ...entry.via_clients.map((client) => client.full_name),
    ].some((text) => text.toLowerCase().includes(needle))
  })
})

function resetFilters(): void {
  search.value = ''
  sourceId.value = ''
}

const commentFor = ref<Credential | null>(null)
const commentOpen = computed({
  get: () => commentFor.value !== null,
  set: (open: boolean) => {
    if (!open) commentFor.value = null
  },
})

// ---- Revoke a direct grant ----
const revokeCredential = useRevokeCredentialAccess(() => user.id)
const credentialToRevoke = ref<AccessibleCredential | null>(null)
const revokeCredentialOpen = computed({
  get: () => credentialToRevoke.value !== null,
  set: (open: boolean) => {
    if (!open) credentialToRevoke.value = null
  },
})
/** After revoking: offer to change the password the user may have seen. */
const changeSuggestion = ref<AccessibleCredential | null>(null)
const changeSuggestionOpen = computed({
  get: () => changeSuggestion.value !== null,
  set: (open: boolean) => {
    if (!open) changeSuggestion.value = null
  },
})

async function confirmRevokeCredential(): Promise<void> {
  const entry = credentialToRevoke.value
  if (!entry) return
  try {
    const result = await revokeCredential.mutateAsync(entry.credential.id)
    credentialToRevoke.value = null
    if (result.still_accessible) {
      toast.success(t('access.toast.revokedStillVisible'))
    } else {
      toast.success(t('access.toast.revoked'))
      changeSuggestion.value = entry
    }
  } catch (caught) {
    toast.error(errorMessage(caught))
  }
}

function goChangePassword(): void {
  const entry = changeSuggestion.value
  changeSuggestion.value = null
  if (entry) {
    void router.push({ name: 'source-detail', params: { sourceId: entry.credential.source_id } })
  }
}

// ---- Revoke a client grant ----
const revokeClient = useRevokeClientAccess(() => user.id)
const clientToRevoke = ref<ClientGrant | null>(null)
const revokeClientOpen = computed({
  get: () => clientToRevoke.value !== null,
  set: (open: boolean) => {
    if (!open) clientToRevoke.value = null
  },
})

async function confirmRevokeClient(): Promise<void> {
  const grant = clientToRevoke.value
  if (!grant) return
  try {
    await revokeClient.mutateAsync(grant.client.id)
    clientToRevoke.value = null
    toast.success(t('access.toast.revoked'))
  } catch (caught) {
    toast.error(errorMessage(caught))
  }
}
</script>

<template>
  <section class="user-access">
    <div class="user-access__header">
      <h2 class="user-access__title">
        {{ t('access.title') }}
      </h2>
      <BaseButton
        v-if="canGrant && access"
        @click="grantOpen = true"
      >
        <Plus
          :size="16"
          aria-hidden="true"
        />
        {{ t('access.add') }}
      </BaseButton>
    </div>

    <p
      v-if="isPending"
      class="user-access__muted"
    >
      {{ t('common.loading') }}
    </p>

    <BaseEmptyState
      v-else-if="isError || !access"
      :title="t('common.loadError')"
      :text="errorMessage(error)"
    >
      <BaseButton
        variant="secondary"
        @click="refetch()"
      >
        {{ t('common.retry') }}
      </BaseButton>
    </BaseEmptyState>

    <BaseEmptyState
      v-else-if="!access.credentials.length && !access.clients.length"
      :title="t('access.empty.title')"
      :text="t('access.empty.text')"
    />

    <template v-else>
      <div
        v-if="access.clients.length"
        class="user-access__clients"
      >
        <h3 class="user-access__subtitle">
          {{ t('access.clients') }}
        </h3>
        <ul class="user-access__chips">
          <li
            v-for="grant in access.clients"
            :key="grant.client.id"
            class="user-access__chip"
          >
            <RouterLink
              :to="{ name: 'client-detail', params: { clientId: grant.client.id } }"
              class="user-access__chip-link"
            >
              {{ grant.client.full_name }}
            </RouterLink>
            <span class="user-access__muted">
              {{ t('access.grant.credentialCount', { count: grant.credential_count }) }}
            </span>
            <BaseIconButton
              :label="t('access.revokeClient', { name: grant.client.full_name })"
              @click="clientToRevoke = grant"
            >
              <X
                :size="14"
                aria-hidden="true"
              />
            </BaseIconButton>
          </li>
        </ul>
      </div>

      <div
        v-if="access.credentials.length"
        class="user-access__filters"
      >
        <BaseSearchInput
          v-model="search"
          :label="t('common.search')"
          :placeholder="t('access.searchPlaceholder')"
        />
        <BaseComboboxSelect
          v-model="sourceId"
          :label="t('access.mine.sourceFilter')"
          :options="sourceOptions"
        />
        <BaseButton
          v-if="isFiltered"
          variant="secondary"
          @click="resetFilters"
        >
          {{ t('common.resetFilters') }}
        </BaseButton>
      </div>

      <p
        v-if="access.credentials.length && !shownCredentials.length"
        class="user-access__muted"
      >
        {{ t('common.nothingFound') }}
      </p>

      <div
        v-else-if="access.credentials.length"
        class="user-access__table-card"
      >
        <table class="user-access__table">
          <thead>
            <tr>
              <th scope="col">
                {{ t('access.columns.source') }}
              </th>
              <th scope="col">
                {{ t('access.columns.login') }}
              </th>
              <th scope="col">
                {{ t('access.columns.password') }}
              </th>
              <th scope="col">
                {{ t('access.columns.comment') }}
              </th>
              <th scope="col">
                {{ t('access.columns.via') }}
              </th>
              <th scope="col">
                <span class="visually-hidden">{{ t('access.columns.actions') }}</span>
              </th>
            </tr>
          </thead>
          <tbody>
            <tr
              v-for="entry in shownCredentials"
              :key="entry.credential.id"
            >
              <td>
                <RouterLink
                  :to="{ name: 'source-detail', params: { sourceId: entry.credential.source_id } }"
                  class="user-access__source"
                >
                  <SourceLogo :source="entry.credential.source" />
                  {{ entry.credential.source.name }}
                </RouterLink>
              </td>
              <td class="user-access__login">
                {{ entry.credential.login }}
              </td>
              <td>
                <CredentialSecret :credential-id="entry.credential.id" />
              </td>
              <td>
                <BaseIconButton
                  v-if="entry.credential.has_comment"
                  :label="t('credentials.actions.comment')"
                  @click="commentFor = entry.credential"
                >
                  <MessageSquareText
                    :size="16"
                    aria-hidden="true"
                  />
                </BaseIconButton>
                <span
                  v-else
                  class="user-access__muted"
                >—</span>
              </td>
              <td>
                <div class="user-access__paths">
                  <BaseBadge
                    v-if="entry.direct"
                    tone="blue"
                  >
                    {{ t('access.direct') }}
                  </BaseBadge>
                  <BaseBadge
                    v-for="client in entry.via_clients"
                    :key="client.id"
                    tone="purple"
                  >
                    {{ t('access.viaClient', { name: client.full_name }) }}
                  </BaseBadge>
                </div>
              </td>
              <td class="user-access__actions">
                <BaseButton
                  v-if="entry.direct"
                  variant="secondary"
                  @click="credentialToRevoke = entry"
                >
                  {{ t('access.revoke') }}
                </BaseButton>
              </td>
            </tr>
          </tbody>
        </table>
      </div>
    </template>

    <GrantAccessDialog
      v-if="access"
      v-model:open="grantOpen"
      :user-id="user.id"
      :access="access"
    />
    <CredentialCommentDialog
      v-if="commentFor"
      v-model:open="commentOpen"
      :credential="commentFor"
    />
    <BaseConfirmDialog
      v-model:open="revokeCredentialOpen"
      danger
      :title="t('access.confirmRevoke.title')"
      :text="
        t('access.confirmRevoke.credential', {
          login: credentialToRevoke?.credential.login ?? '',
          source: credentialToRevoke?.credential.source.name ?? '',
        })
      "
      :confirm-label="t('access.revoke')"
      :pending="revokeCredential.isPending.value"
      @confirm="confirmRevokeCredential"
    />
    <BaseConfirmDialog
      v-model:open="revokeClientOpen"
      danger
      :title="t('access.confirmRevoke.title')"
      :text="t('access.confirmRevoke.client', { name: clientToRevoke?.client.full_name ?? '' })"
      :confirm-label="t('access.revoke')"
      :pending="revokeClient.isPending.value"
      @confirm="confirmRevokeClient"
    />
    <BaseConfirmDialog
      v-model:open="changeSuggestionOpen"
      :title="t('access.changePassword.title')"
      :text="
        t('access.changePassword.text', {
          name: user.full_name,
          login: changeSuggestion?.credential.login ?? '',
        })
      "
      :confirm-label="t('access.changePassword.confirm')"
      @confirm="goChangePassword"
    />
  </section>
</template>

<style scoped>
.user-access {
  display: flex;
  flex-direction: column;
  gap: var(--space-4);
  margin-top: var(--space-6);
}

/* Source names and "Забрати доступ" stay on one line. */
.user-access__source,
.user-access__actions {
  white-space: nowrap;
}

.user-access__filters {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: var(--space-3);
  margin-bottom: var(--space-4);
}

.user-access__header {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  justify-content: space-between;
  gap: var(--space-3);
}

.user-access__title {
  margin: 0;
  font-family: var(--font-display);
  font-size: var(--text-section-title);
  font-weight: 600;
}

.user-access__subtitle {
  margin: 0 0 var(--space-2);
  font-size: var(--text-secondary);
  font-weight: 500;
  color: var(--color-text-muted);
}

.user-access__chips {
  display: flex;
  flex-wrap: wrap;
  gap: var(--space-2);
  margin: 0;
  padding: 0;
  list-style: none;
}

.user-access__chip {
  display: inline-flex;
  align-items: center;
  gap: var(--space-2);
  padding: var(--space-1) var(--space-1) var(--space-1) var(--space-4);
  border-radius: var(--radius-pill);
  background: var(--color-purple-bg);
}

.user-access__chip-link {
  color: var(--color-purple-text);
  font-weight: 600;
  text-decoration: none;
}

.user-access__table-card {
  overflow-x: auto;
  padding: var(--space-2);
  background: var(--color-card);
  border-radius: var(--radius-card);
}

.user-access__table {
  width: 100%;
  border-collapse: collapse;
}

.user-access__table th {
  padding: var(--space-3) var(--space-4);
  font-size: var(--text-small);
  font-weight: 500;
  color: var(--color-text-muted);
  text-align: left;
}

.user-access__table td {
  height: var(--table-row-height);
  padding: var(--space-2) var(--space-4);
  border-top: 1px solid var(--color-divider);
}

.user-access__source {
  display: inline-flex;
  align-items: center;
  gap: var(--space-3);
  color: var(--color-text);
  font-weight: 600;
  text-decoration: none;
}

.user-access__login {
  font-family: var(--font-mono);
}

.user-access__paths {
  display: flex;
  flex-wrap: wrap;
  gap: var(--space-1);
}

.user-access__actions {
  text-align: right;
}

.user-access__muted {
  margin: 0;
  font-size: var(--text-small);
  color: var(--color-text-muted);
}
</style>
