<script setup lang="ts">
import { ArrowLeft, Check, ChevronRight, MessageSquareText, Plus } from '@lucide/vue'
import { TabsContent, TabsList, TabsRoot, TabsTrigger } from 'reka-ui'
import { computed, ref, watch } from 'vue'
import { useI18n } from 'vue-i18n'

import type { Client, Credential, UserAccess } from '@/api/types'
import BaseBadge from '@/components/BaseBadge.vue'
import BaseButton from '@/components/BaseButton.vue'
import BaseCheckbox from '@/components/BaseCheckbox.vue'
import BaseDialog from '@/components/BaseDialog.vue'
import BaseIconButton from '@/components/BaseIconButton.vue'
import BaseSearchInput from '@/components/BaseSearchInput.vue'
import { useDebouncedModel } from '@/composables/useDebouncedModel'
import { useErrorMessage } from '@/composables/useErrorMessage'
import { useToastStore } from '@/composables/useToastStore'
import { useGrantAccess } from '@/features/access/queries'
import { CLIENT_OPTIONS_LIMIT, useClientListQuery } from '@/features/clients/queries'
import CredentialCommentDialog from '@/features/credentials/CredentialCommentDialog.vue'
import CredentialSecret from '@/features/credentials/CredentialSecret.vue'
import { useCredentialSearchQuery } from '@/features/credentials/queries'
import SourceLogo from '@/features/sources/SourceLogo.vue'

/**
 * ТЗ 8.3 "Додати доступ".
 * - "Паролі": every password with source, login, password and comment; choosing one
 *   grants it at once.
 * - "Клієнти": name and phone; a client opens its passwords with checkboxes and
 *   "Додати доступи", or the whole client can be granted (ТЗ 5.3, option 2).
 */
const { userId, access } = defineProps<{ userId: string; access: UserAccess }>()

const open = defineModel<boolean>('open', { required: true })

const { t } = useI18n()
const toast = useToastStore()
const errorMessage = useErrorMessage()
const grantAccess = useGrantAccess(() => userId)

const tab = ref<'credentials' | 'clients'>('credentials')
const query = ref('')
const search = useDebouncedModel(
  () => query.value,
  (value) => (query.value = value),
)
/** The client whose passwords are open in the "Клієнти" tab. */
const client = ref<Client | null>(null)
const clientQuery = ref('')
const clientSearch = useDebouncedModel(
  () => clientQuery.value,
  (value) => (clientQuery.value = value),
)
const selected = ref(new Set<string>())

watch(open, (isOpen) => {
  if (!isOpen) return
  tab.value = 'credentials'
  query.value = ''
  closeClient()
})

function closeClient(): void {
  client.value = null
  clientQuery.value = ''
  selected.value = new Set()
}

/** Passwords the user already sees, directly or through a client. */
const visibleIds = computed(() => new Set(access.credentials.map((entry) => entry.credential.id)))
const grantedClientIds = computed(() => new Set(access.clients.map((grant) => grant.client.id)))

async function grant(data: { credential_ids?: string[]; client_ids?: string[] }, message: string): Promise<boolean> {
  try {
    await grantAccess.mutateAsync({ credential_ids: data.credential_ids ?? [], client_ids: data.client_ids ?? [] })
    toast.success(message)
    return true
  } catch (error) {
    toast.error(errorMessage(error))
    return false
  }
}

// ---- "Паролі": one click grants ----
const credentials = useCredentialSearchQuery(
  () => ({ q: query.value.trim() || undefined, limit: CLIENT_OPTIONS_LIMIT, offset: 0 }),
  () => open.value && tab.value === 'credentials',
)
const credentialItems = computed(() => credentials.data.value?.items ?? [])

function grantOne(credential: Credential): void {
  void grant(
    { credential_ids: [credential.id] },
    t('access.grant.grantedOne', { login: credential.login, source: credential.source.name }),
  )
}

// ---- "Клієнти": a client's passwords with checkboxes, or the whole client ----
const clients = useClientListQuery(() => ({
  q: query.value.trim() || undefined,
  limit: CLIENT_OPTIONS_LIMIT,
  offset: 0,
}))
const clientItems = computed(() => clients.data.value?.items ?? [])

const clientCredentials = useCredentialSearchQuery(
  () => ({
    client_id: client.value?.id,
    q: clientQuery.value.trim() || undefined,
    limit: CLIENT_OPTIONS_LIMIT,
    offset: 0,
  }),
  () => open.value && client.value !== null,
)
const clientCredentialItems = computed(() => clientCredentials.data.value?.items ?? [])
const selectable = computed(() =>
  clientCredentialItems.value.filter((credential) => !visibleIds.value.has(credential.id)),
)
const allSelected = computed({
  get: () =>
    selectable.value.length > 0 &&
    selectable.value.every((credential) => selected.value.has(credential.id)),
  set: (value: boolean) => {
    selected.value = value ? new Set(selectable.value.map((credential) => credential.id)) : new Set()
  },
})

function toggle(id: string, checked: boolean): void {
  const next = new Set(selected.value)
  if (checked) next.add(id)
  else next.delete(id)
  selected.value = next
}

async function grantSelected(): Promise<void> {
  const ids = [...selected.value]
  if (await grant({ credential_ids: ids }, t('access.grant.grantedMany', { count: ids.length }, ids.length))) {
    selected.value = new Set()
  }
}

async function grantWholeClient(): Promise<void> {
  if (!client.value) return
  await grant({ client_ids: [client.value.id] }, t('access.grant.grantedClient', { name: client.value.full_name }))
}

// ---- Comment, read in its own dialog ----
const commentFor = ref<Credential | null>(null)
const commentOpen = computed({
  get: () => commentFor.value !== null,
  set: (value: boolean) => {
    if (!value) commentFor.value = null
  },
})
</script>

<template>
  <BaseDialog
    v-model:open="open"
    wide
    :title="t('access.grant.title')"
    :description="t('access.grant.description')"
  >
    <TabsRoot
      v-model="tab"
      class="grant-access"
    >
      <div class="grant-access__top">
        <TabsList
          class="grant-access__tabs"
          :aria-label="t('access.grant.title')"
        >
          <TabsTrigger
            value="credentials"
            class="grant-access__tab"
          >
            {{ t('access.grant.credentialsTab') }}
          </TabsTrigger>
          <TabsTrigger
            value="clients"
            class="grant-access__tab"
          >
            {{ t('access.grant.clientsTab') }}
          </TabsTrigger>
        </TabsList>
        <BaseSearchInput
          v-if="!client || tab === 'credentials'"
          v-model="search"
          class="grant-access__search"
          :label="t('common.search')"
          :placeholder="tab === 'credentials' ? t('access.grant.credentialSearch') : t('clients.searchPlaceholder')"
        />
      </div>

      <!-- ---- Паролі ---- -->
      <TabsContent
        value="credentials"
        class="grant-access__panel"
      >
        <ul
          class="grant-access__list"
          :aria-busy="credentials.isFetching.value"
        >
          <li
            v-for="credential in credentialItems"
            :key="credential.id"
            class="grant-access__item"
          >
            <span class="grant-access__source">
              <SourceLogo :source="credential.source" />
              <span class="grant-access__names">
                <span class="grant-access__login">{{ credential.login }}</span>
                <span class="grant-access__meta">{{ credential.source.name }}</span>
              </span>
            </span>
            <CredentialSecret :credential-id="credential.id" />
            <BaseIconButton
              v-if="credential.has_comment"
              :label="t('credentials.actions.comment')"
              @click="commentFor = credential"
            >
              <MessageSquareText
                :size="16"
                aria-hidden="true"
              />
            </BaseIconButton>
            <span
              v-else
              class="grant-access__no-comment"
              aria-hidden="true"
            >—</span>
            <BaseBadge
              v-if="visibleIds.has(credential.id)"
              tone="green"
              class="grant-access__action"
            >
              <Check
                :size="12"
                aria-hidden="true"
              />
              {{ t('access.grant.alreadyGranted') }}
            </BaseBadge>
            <BaseButton
              v-else
              variant="outline"
              size="small"
              class="grant-access__action"
              :disabled="grantAccess.isPending.value"
              @click="grantOne(credential)"
            >
              <Plus
                :size="14"
                aria-hidden="true"
              />
              {{ t('access.grant.grantOne') }}
            </BaseButton>
          </li>
          <li
            v-if="!credentials.isPending.value && !credentialItems.length"
            class="grant-access__empty"
          >
            {{ t('common.nothingFound') }}
          </li>
        </ul>
      </TabsContent>

      <!-- ---- Клієнти ---- -->
      <TabsContent
        value="clients"
        class="grant-access__panel"
      >
        <ul
          v-if="!client"
          class="grant-access__list"
        >
          <li
            v-for="item in clientItems"
            :key="item.id"
          >
            <button
              type="button"
              class="grant-access__item grant-access__client"
              @click="client = item"
            >
              <span class="grant-access__names">
                <span class="grant-access__login">{{ item.full_name }}</span>
                <span class="grant-access__meta">{{ item.phone ?? t('common.notSet') }}</span>
              </span>
              <span class="grant-access__meta">
                {{
                  grantedClientIds.has(item.id)
                    ? t('access.grant.alreadyGranted')
                    : t('access.grant.credentialCount', { count: item.credential_count })
                }}
              </span>
              <ChevronRight
                :size="16"
                aria-hidden="true"
              />
            </button>
          </li>
          <li
            v-if="!clients.isPending.value && !clientItems.length"
            class="grant-access__empty"
          >
            {{ t('common.nothingFound') }}
          </li>
        </ul>

        <template v-else>
          <div class="grant-access__client-head">
            <BaseButton
              variant="ghost"
              size="small"
              @click="closeClient"
            >
              <ArrowLeft
                :size="14"
                aria-hidden="true"
              />
              {{ t('access.grant.backToClients') }}
            </BaseButton>
            <span class="grant-access__client-name">{{ client.full_name }}</span>
            <BaseBadge
              v-if="grantedClientIds.has(client.id)"
              tone="green"
            >
              {{ t('access.grant.clientGranted') }}
            </BaseBadge>
            <BaseButton
              v-else
              variant="secondary"
              size="small"
              :disabled="grantAccess.isPending.value"
              @click="grantWholeClient"
            >
              {{ t('access.grant.wholeClient') }}
            </BaseButton>
          </div>
          <BaseSearchInput
            v-model="clientSearch"
            :label="t('common.search')"
            :placeholder="t('access.grant.credentialSearch')"
          />
          <BaseCheckbox
            v-if="selectable.length"
            v-model="allSelected"
            class="grant-access__select-all"
            :label="t('access.grant.selectAll', { count: selectable.length })"
          />
          <ul class="grant-access__list">
            <li
              v-for="credential in clientCredentialItems"
              :key="credential.id"
              class="grant-access__item"
            >
              <BaseCheckbox
                :model-value="visibleIds.has(credential.id) || selected.has(credential.id)"
                :disabled="visibleIds.has(credential.id)"
                :label="`${credential.source.name} · ${credential.login}`"
                @update:model-value="toggle(credential.id, $event)"
              />
              <CredentialSecret :credential-id="credential.id" />
              <BaseIconButton
                v-if="credential.has_comment"
                :label="t('credentials.actions.comment')"
                @click="commentFor = credential"
              >
                <MessageSquareText
                  :size="16"
                  aria-hidden="true"
                />
              </BaseIconButton>
              <span
                v-else
                class="grant-access__no-comment"
                aria-hidden="true"
              >—</span>
            </li>
            <li
              v-if="!clientCredentials.isPending.value && !clientCredentialItems.length"
              class="grant-access__empty"
            >
              {{ t('common.nothingFound') }}
            </li>
          </ul>
        </template>
      </TabsContent>
    </TabsRoot>

    <CredentialCommentDialog
      v-if="commentFor"
      v-model:open="commentOpen"
      :credential="commentFor"
      readonly
    />

    <template #footer>
      <BaseButton
        variant="secondary"
        @click="open = false"
      >
        {{ t('access.grant.done') }}
      </BaseButton>
      <BaseButton
        v-if="tab === 'clients' && client"
        :disabled="!selected.size || grantAccess.isPending.value"
        @click="grantSelected"
      >
        {{ selected.size ? t('access.grant.submitCount', { count: selected.size }) : t('access.grant.submit') }}
      </BaseButton>
    </template>
  </BaseDialog>
</template>

<style scoped>
.grant-access {
  display: flex;
  flex-direction: column;
  gap: var(--space-4);
}

.grant-access__top {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: var(--space-3);
}

.grant-access__search {
  flex: 1 1 240px;
}

.grant-access__tabs {
  display: inline-flex;
  gap: var(--space-1);
  width: fit-content;
  padding: var(--space-1);
  border-radius: var(--radius-pill);
  background: var(--color-panel);
}

.grant-access__tab {
  display: inline-flex;
  align-items: center;
  gap: var(--space-2);
  height: var(--icon-button-size);
  padding: 0 var(--space-4);
  border: 0;
  border-radius: var(--radius-pill);
  background: transparent;
  color: var(--color-text-muted);
  font: inherit;
  cursor: pointer;
}

.grant-access__tab[data-state='active'] {
  background: var(--color-card);
  color: var(--color-text);
  font-weight: 600;
}

.grant-access__tab:focus-visible {
  outline: var(--focus-ring);
  outline-offset: var(--focus-ring-offset);
}

.grant-access__panel {
  display: flex;
  flex-direction: column;
  gap: var(--space-3);
}

/* In a column, the search keeps its height instead of growing like in a toolbar. */
.grant-access__panel > .base-search-input {
  flex: none;
}

.grant-access__list {
  display: flex;
  flex-direction: column;
  max-height: 360px;
  margin: 0;
  padding: var(--space-2);
  overflow-y: auto;
  border-radius: var(--radius-icon-button);
  background: var(--color-panel);
  list-style: none;
}

.grant-access__item {
  display: flex;
  align-items: center;
  gap: var(--space-3);
  min-height: 52px;
  padding: var(--space-2) var(--space-3);
}

.grant-access__list > li + li {
  border-top: 1px solid var(--color-divider);
}

/* A client row is one button: click anywhere to open its passwords. */
.grant-access__client {
  width: 100%;
  border: 0;
  border-radius: var(--radius-icon-button);
  background: transparent;
  color: inherit;
  font: inherit;
  text-align: left;
  cursor: pointer;
}

.grant-access__client:hover {
  background: var(--color-card);
}

.grant-access__client .grant-access__names {
  flex: 1;
}

.grant-access__source {
  display: flex;
  flex: 1;
  align-items: center;
  gap: var(--space-3);
  min-width: 0;
}

.grant-access__names {
  display: flex;
  flex-direction: column;
  min-width: 0;
}

.grant-access__login {
  overflow: hidden;
  font-weight: 600;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.grant-access__item > :deep(.base-checkbox) {
  flex: 1;
  min-width: 0;
}

.grant-access__action {
  flex-shrink: 0;
  min-width: 96px;
  justify-content: center;
}

.grant-access__no-comment {
  display: inline-grid;
  place-items: center;
  width: var(--icon-button-size);
  color: var(--color-text-muted);
}

.grant-access__client-head {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: var(--space-3);
}

.grant-access__client-name {
  flex: 1;
  font-weight: 600;
}

.grant-access__meta,
.grant-access__empty {
  margin: 0;
  font-size: var(--text-small);
  color: var(--color-text-muted);
}

.grant-access__empty {
  padding: var(--space-3);
}

.grant-access__select-all {
  padding: 0 var(--space-3);
}
</style>
