<script setup lang="ts">
import { TabsContent, TabsList, TabsRoot, TabsTrigger } from 'reka-ui'
import { computed, reactive, ref, watch } from 'vue'
import { useI18n } from 'vue-i18n'

import type { UserAccess } from '@/api/types'
import BaseButton from '@/components/BaseButton.vue'
import BaseCheckbox from '@/components/BaseCheckbox.vue'
import BaseComboboxSelect from '@/components/BaseComboboxSelect.vue'
import BaseDialog from '@/components/BaseDialog.vue'
import BaseSearchInput from '@/components/BaseSearchInput.vue'
import { useDebouncedModel } from '@/composables/useDebouncedModel'
import { useErrorMessage } from '@/composables/useErrorMessage'
import { useToastStore } from '@/composables/useToastStore'
import { useGrantAccess } from '@/features/access/queries'
import { CLIENT_OPTIONS_LIMIT, useClientListQuery, useClientOptions } from '@/features/clients/queries'
import { useCredentialSearchQuery } from '@/features/credentials/queries'

/**
 * "Додати доступ": pick single passwords (optionally narrowed to one client's) or whole
 * clients with checkboxes. Grants that already exist are shown checked and locked.
 */
const { userId, access } = defineProps<{ userId: string; access: UserAccess }>()

const open = defineModel<boolean>('open', { required: true })

const { t } = useI18n()
const toast = useToastStore()
const errorMessage = useErrorMessage()

const tab = ref<'credentials' | 'clients'>('credentials')
const filters = reactive({ credentialQuery: '', clientId: '', clientQuery: '' })
const selectedCredentials = ref(new Set<string>())
const selectedClients = ref(new Set<string>())
const error = ref('')
const credentialSearch = useDebouncedModel(
  () => filters.credentialQuery,
  (value) => (filters.credentialQuery = value),
)
const clientSearch = useDebouncedModel(
  () => filters.clientQuery,
  (value) => (filters.clientQuery = value),
)

watch(open, (isOpen) => {
  if (!isOpen) return
  tab.value = 'credentials'
  Object.assign(filters, { credentialQuery: '', clientId: '', clientQuery: '' })
  selectedCredentials.value = new Set()
  selectedClients.value = new Set()
  error.value = ''
})

const directIds = computed(
  () => new Set(access.credentials.filter((entry) => entry.direct).map((e) => e.credential.id)),
)
const grantedClientIds = computed(() => new Set(access.clients.map((grant) => grant.client.id)))

// ---- Passwords tab ----
const credentials = useCredentialSearchQuery(
  () => ({
    q: filters.credentialQuery.trim() || undefined,
    client_id: filters.clientId || undefined,
    limit: CLIENT_OPTIONS_LIMIT,
    offset: 0,
  }),
  open,
)
const credentialItems = computed(() => credentials.data.value?.items ?? [])
const selectable = computed(() =>
  credentialItems.value.filter((credential) => !directIds.value.has(credential.id)),
)
const allSelected = computed({
  get: () =>
    selectable.value.length > 0 &&
    selectable.value.every((credential) => selectedCredentials.value.has(credential.id)),
  set: (value: boolean) => {
    const next = new Set(selectedCredentials.value)
    for (const credential of selectable.value) {
      if (value) next.add(credential.id)
      else next.delete(credential.id)
    }
    selectedCredentials.value = next
  },
})

const clientOptions = useClientOptions(open)
const clientFilterOptions = computed(() => [
  { value: '', label: t('access.grant.allClients') },
  ...clientOptions.value,
])

// ---- Clients tab ----
const clients = useClientListQuery(() => ({
  q: filters.clientQuery.trim() || undefined,
  limit: CLIENT_OPTIONS_LIMIT,
  offset: 0,
}))
const clientItems = computed(() => clients.data.value?.items ?? [])

function toggled(selection: Set<string>, id: string, checked: boolean): Set<string> {
  const next = new Set(selection)
  if (checked) next.add(id)
  else next.delete(id)
  return next
}

function toggleCredential(id: string, checked: boolean): void {
  selectedCredentials.value = toggled(selectedCredentials.value, id, checked)
}

function toggleClient(id: string, checked: boolean): void {
  selectedClients.value = toggled(selectedClients.value, id, checked)
}

// ---- Submit ----
const grantAccess = useGrantAccess(() => userId)
const count = computed(() => selectedCredentials.value.size + selectedClients.value.size)

async function submit(): Promise<void> {
  error.value = ''
  try {
    await grantAccess.mutateAsync({
      credential_ids: [...selectedCredentials.value],
      client_ids: [...selectedClients.value],
    })
    toast.success(t('access.toast.granted'))
    open.value = false
  } catch (caught) {
    error.value = errorMessage(caught)
  }
}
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
      <TabsList
        class="grant-access__tabs"
        :aria-label="t('access.grant.title')"
      >
        <TabsTrigger
          value="credentials"
          class="grant-access__tab"
        >
          {{ t('access.grant.credentialsTab') }}
          <span
            v-if="selectedCredentials.size"
            class="grant-access__count"
          >{{ selectedCredentials.size }}</span>
        </TabsTrigger>
        <TabsTrigger
          value="clients"
          class="grant-access__tab"
        >
          {{ t('access.grant.clientsTab') }}
          <span
            v-if="selectedClients.size"
            class="grant-access__count"
          >{{ selectedClients.size }}</span>
        </TabsTrigger>
      </TabsList>

      <TabsContent
        value="credentials"
        class="grant-access__panel"
      >
        <div class="grant-access__filters">
          <BaseSearchInput
            v-model="credentialSearch"
            :label="t('common.search')"
            :placeholder="t('access.grant.credentialSearch')"
          />
          <BaseComboboxSelect
            v-model="filters.clientId"
            :options="clientFilterOptions"
            :label="t('access.grant.clientFilter')"
          />
        </div>
        <BaseCheckbox
          v-if="selectable.length"
          v-model="allSelected"
          class="grant-access__select-all"
          :label="t('access.grant.selectAll', { count: selectable.length })"
        />
        <ul
          class="grant-access__list"
          :aria-busy="credentials.isFetching.value"
        >
          <li
            v-for="credential in credentialItems"
            :key="credential.id"
            class="grant-access__item"
          >
            <BaseCheckbox
              :model-value="directIds.has(credential.id) || selectedCredentials.has(credential.id)"
              :disabled="directIds.has(credential.id)"
              :label="`${credential.source.name} · ${credential.login}`"
              @update:model-value="toggleCredential(credential.id, $event)"
            />
            <span class="grant-access__meta">
              {{
                directIds.has(credential.id)
                  ? t('access.grant.alreadyGranted')
                  : credential.client?.full_name
              }}
            </span>
          </li>
          <li
            v-if="!credentials.isPending.value && !credentialItems.length"
            class="grant-access__empty"
          >
            {{ t('common.nothingFound') }}
          </li>
        </ul>
      </TabsContent>

      <TabsContent
        value="clients"
        class="grant-access__panel"
      >
        <p class="grant-access__note">
          {{ t('access.grant.clientsNote') }}
        </p>
        <BaseSearchInput
          v-model="clientSearch"
          :label="t('common.search')"
          :placeholder="t('clients.searchPlaceholder')"
        />
        <ul class="grant-access__list">
          <li
            v-for="client in clientItems"
            :key="client.id"
            class="grant-access__item"
          >
            <BaseCheckbox
              :model-value="grantedClientIds.has(client.id) || selectedClients.has(client.id)"
              :disabled="grantedClientIds.has(client.id)"
              :label="client.full_name"
              @update:model-value="toggleClient(client.id, $event)"
            />
            <span class="grant-access__meta">
              {{
                grantedClientIds.has(client.id)
                  ? t('access.grant.alreadyGranted')
                  : t('access.grant.credentialCount', { count: client.credential_count })
              }}
            </span>
          </li>
          <li
            v-if="!clients.isPending.value && !clientItems.length"
            class="grant-access__empty"
          >
            {{ t('common.nothingFound') }}
          </li>
        </ul>
      </TabsContent>
    </TabsRoot>

    <p
      v-if="error"
      class="grant-access__error"
      role="alert"
    >
      {{ error }}
    </p>

    <template #footer>
      <BaseButton
        variant="secondary"
        @click="open = false"
      >
        {{ t('common.cancel') }}
      </BaseButton>
      <BaseButton
        :disabled="!count || grantAccess.isPending.value"
        @click="submit"
      >
        {{ count ? t('access.grant.submitCount', { count }) : t('access.grant.submit') }}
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

.grant-access__count {
  min-width: 20px;
  padding: 0 var(--space-1);
  border-radius: var(--radius-pill);
  background: var(--color-primary);
  color: var(--color-primary-text);
  font-size: var(--text-small);
  text-align: center;
}

.grant-access__panel {
  display: flex;
  flex-direction: column;
  gap: var(--space-3);
}

.grant-access__filters {
  display: flex;
  flex-wrap: wrap;
  gap: var(--space-3);
}

.grant-access__list {
  display: flex;
  flex-direction: column;
  max-height: 320px;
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
  justify-content: space-between;
  gap: var(--space-3);
  padding: var(--space-2) var(--space-3);
}

.grant-access__item + .grant-access__item {
  border-top: 1px solid var(--color-divider);
}

.grant-access__meta,
.grant-access__note,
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

.grant-access__error {
  margin: var(--space-3) 0 0;
  color: var(--color-danger);
}
</style>
