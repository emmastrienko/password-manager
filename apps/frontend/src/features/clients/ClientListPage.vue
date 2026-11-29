<script setup lang="ts">
import { Plus, Trash2 } from '@lucide/vue'
import { computed, ref } from 'vue'
import { useI18n } from 'vue-i18n'
import { RouterLink, useRouter } from 'vue-router'

import type { Client } from '@/api/types'
import BaseBadge from '@/components/BaseBadge.vue'
import BaseButton from '@/components/BaseButton.vue'
import BaseConfirmDialog from '@/components/BaseConfirmDialog.vue'
import BaseEmptyState from '@/components/BaseEmptyState.vue'
import BaseIconButton from '@/components/BaseIconButton.vue'
import BasePageHeader from '@/components/BasePageHeader.vue'
import BasePager from '@/components/BasePager.vue'
import BaseSearchInput from '@/components/BaseSearchInput.vue'
import BaseStatCard from '@/components/BaseStatCard.vue'
import { useDebouncedModel } from '@/composables/useDebouncedModel'
import { useErrorMessage } from '@/composables/useErrorMessage'
import { useListFilters } from '@/composables/useListFilters'
import { useToastStore } from '@/composables/useToastStore'
import ClientFormDialog from '@/features/clients/ClientFormDialog.vue'
import { useClientListQuery, useDeleteClient } from '@/features/clients/queries'
import CredentialFormDialog from '@/features/credentials/CredentialFormDialog.vue'

const PAGE_SIZE = 50

const { t } = useI18n()
const router = useRouter()
const toast = useToastStore()
const errorMessage = useErrorMessage()

const { filters, offset, isFiltered, update, setOffset, reset } = useListFilters(['q'] as const)
const search = useDebouncedModel(
  () => filters.value.q,
  (q) => update({ q }),
)

const { data, isPending, isError, error, refetch } = useClientListQuery(() => ({
  q: filters.value.q.trim() || undefined,
  limit: PAGE_SIZE,
  offset: offset.value,
}))

const clients = computed(() => data.value?.items ?? [])
const total = computed(() => data.value?.total ?? 0)

const createOpen = ref(false)

function onCreated(client: Client): void {
  toast.success(t('clients.toast.created'))
  void router.push({ name: 'client-detail', params: { clientId: client.id } })
}

function openClient(id: string): void {
  void router.push({ name: 'client-detail', params: { clientId: id } })
}

// ---- Row actions (ТЗ 5.3): add a password for the client, or delete the client ----
const addFor = ref<Client | null>(null)
const addOpen = computed({
  get: () => addFor.value !== null,
  set: (value: boolean) => {
    if (!value) addFor.value = null
  },
})

const deleteTarget = ref<Client | null>(null)
const deleteOpen = computed({
  get: () => deleteTarget.value !== null,
  set: (value: boolean) => {
    if (!value) deleteTarget.value = null
  },
})
const deleteClient = useDeleteClient(() => deleteTarget.value?.id ?? '')

async function confirmDelete(): Promise<void> {
  try {
    await deleteClient.mutateAsync()
    toast.success(t('clients.toast.deleted'))
    deleteTarget.value = null
  } catch (error) {
    toast.error(errorMessage(error))
  }
}
</script>

<template>
  <BasePageHeader
    :title="t('clients.title')"
    :subtitle="t('clients.subtitle')"
  >
    <template #actions>
      <BaseButton @click="createOpen = true">
        <Plus
          :size="16"
          aria-hidden="true"
        />
        {{ t('clients.add') }}
      </BaseButton>
    </template>
  </BasePageHeader>

  <div class="client-list-page__stats">
    <BaseStatCard
      :label="t('clients.stats.clients')"
      :value="total"
      tone="purple"
    />
    <BaseStatCard
      :label="t('clients.stats.credentials')"
      :value="data?.credential_total ?? 0"
      tone="purple"
    />
  </div>

  <div class="client-list-page__filters">
    <BaseSearchInput
      v-model="search"
      :label="t('common.search')"
      :placeholder="t('clients.searchPlaceholder')"
    />
    <BaseButton
      v-if="isFiltered"
      variant="secondary"
      @click="reset"
    >
      {{ t('common.resetFilters') }}
    </BaseButton>
  </div>

  <p
    v-if="isPending"
    class="client-list-page__muted"
  >
    {{ t('common.loading') }}
  </p>

  <BaseEmptyState
    v-else-if="isError"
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
    v-else-if="!clients.length"
    :title="isFiltered ? t('common.nothingFound') : t('clients.empty.title')"
    :text="isFiltered ? undefined : t('clients.empty.text')"
  />

  <template v-else>
    <div class="client-list-page__table-card">
      <table class="client-list-page__table">
        <thead>
          <tr>
            <th scope="col">
              {{ t('clients.columns.name') }}
            </th>
            <th scope="col">
              {{ t('clients.columns.phone') }}
            </th>
            <th scope="col">
              {{ t('clients.columns.sources') }}
            </th>
            <th scope="col">
              {{ t('clients.columns.credentials') }}
            </th>
            <th scope="col">
              <span class="visually-hidden">{{ t('clients.columns.actions') }}</span>
            </th>
          </tr>
        </thead>
        <tbody>
          <tr
            v-for="client in clients"
            :key="client.id"
            class="client-list-page__row"
            @click="openClient(client.id)"
          >
            <td>
              <RouterLink
                :to="{ name: 'client-detail', params: { clientId: client.id } }"
                class="client-list-page__name"
                @click.stop
              >
                {{ client.full_name }}
              </RouterLink>
            </td>
            <td class="client-list-page__muted">
              {{ client.phone ?? t('common.notSet') }}
            </td>
            <td>
              <BaseBadge tone="blue">
                {{ client.source_count }}
              </BaseBadge>
            </td>
            <td>
              <BaseBadge tone="purple">
                {{ client.credential_count }}
              </BaseBadge>
            </td>
            <td @click.stop>
              <div class="client-list-page__actions">
                <BaseButton
                  variant="outline"
                  size="small"
                  @click="addFor = client"
                >
                  <Plus
                    :size="14"
                    aria-hidden="true"
                  />
                  {{ t('credentials.add') }}
                </BaseButton>
                <BaseIconButton
                  :label="t('clients.deleteLabel', { name: client.full_name })"
                  @click="deleteTarget = client"
                >
                  <Trash2
                    :size="16"
                    aria-hidden="true"
                  />
                </BaseIconButton>
              </div>
            </td>
          </tr>
        </tbody>
      </table>
    </div>

    <BasePager
      :offset="offset"
      :page-size="PAGE_SIZE"
      :total="total"
      @update:offset="setOffset"
    />
  </template>

  <ClientFormDialog
    v-model:open="createOpen"
    @saved="onCreated"
  />
  <CredentialFormDialog
    v-if="addFor"
    v-model:open="addOpen"
    :client-id="addFor.id"
    @created="toast.success(t('credentials.toast.created'))"
  />
  <BaseConfirmDialog
    v-model:open="deleteOpen"
    danger
    :title="t('clients.confirmDelete.title')"
    :text="t('clients.confirmDelete.text')"
    :confirm-label="t('clients.confirmDelete.confirm')"
    :confirm-text="deleteTarget?.full_name"
    :confirm-text-label="t('clients.confirmDelete.label')"
    :pending="deleteClient.isPending.value"
    @confirm="confirmDelete"
  />
</template>

<style scoped>
.client-list-page__stats {
  display: flex;
  gap: var(--space-3);
  margin-bottom: var(--space-5);
}

.client-list-page__filters {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: var(--space-3);
  margin-bottom: var(--space-4);
}

.client-list-page__actions {
  display: flex;
  align-items: center;
  justify-content: flex-end;
  gap: var(--space-2);
}

.client-list-page__table-card {
  overflow-x: auto;
  padding: var(--space-2);
  background: var(--color-card);
  border-radius: var(--radius-card);
}

.client-list-page__table {
  width: 100%;
  border-collapse: collapse;
}

.client-list-page__table th {
  padding: var(--space-3) var(--space-4);
  font-size: var(--text-small);
  font-weight: 500;
  color: var(--color-text-muted);
  text-align: left;
}

.client-list-page__table td {
  height: var(--table-row-height);
  padding: 0 var(--space-4);
  border-top: 1px solid var(--color-divider);
}

.client-list-page__row {
  cursor: pointer;
}

.client-list-page__row:hover td {
  background: var(--color-panel);
}

.client-list-page__name {
  color: var(--color-text);
  font-weight: 600;
  text-decoration: none;
}

.client-list-page__muted {
  color: var(--color-text-muted);
}
</style>
