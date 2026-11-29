<script setup lang="ts">
import { ArrowLeft, Pencil, Plus, Trash2 } from '@lucide/vue'
import { computed, ref } from 'vue'
import { useI18n } from 'vue-i18n'
import { RouterLink, useRouter } from 'vue-router'

import type { Credential } from '@/api/types'
import BaseButton from '@/components/BaseButton.vue'
import BaseConfirmDialog from '@/components/BaseConfirmDialog.vue'
import BaseEmptyState from '@/components/BaseEmptyState.vue'
import BasePager from '@/components/BasePager.vue'
import BaseSearchInput from '@/components/BaseSearchInput.vue'
import { useDebouncedModel } from '@/composables/useDebouncedModel'
import { useErrorMessage } from '@/composables/useErrorMessage'
import { useToastStore } from '@/composables/useToastStore'
import ClientFormDialog from '@/features/clients/ClientFormDialog.vue'
import {
  useClientGranteesQuery,
  useClientQuery,
  useDeleteClient,
} from '@/features/clients/queries'
import CredentialCommentDialog from '@/features/credentials/CredentialCommentDialog.vue'
import CredentialFormDialog from '@/features/credentials/CredentialFormDialog.vue'
import CredentialTableRow from '@/features/credentials/CredentialTableRow.vue'
import { useCredentialSearchQuery } from '@/features/credentials/queries'
import { formatDateTime } from '@/utils/format'

const { clientId } = defineProps<{ clientId: string }>()

const PAGE_SIZE = 50

const { t } = useI18n()
const router = useRouter()
const toast = useToastStore()
const errorMessage = useErrorMessage()

const { data: client, isPending, isError, error, refetch } = useClientQuery(() => clientId)

// ТЗ 5.4: the client's passwords, searchable, with "Додати пароль" (source picked there).
const offset = ref(0)
const query = ref('')
const search = useDebouncedModel(
  () => query.value,
  (value) => {
    query.value = value
    offset.value = 0
  },
)
const credentials = useCredentialSearchQuery(() => ({
  client_id: clientId,
  q: query.value.trim() || undefined,
  limit: PAGE_SIZE,
  offset: offset.value,
}))
const credentialItems = computed(() => credentials.data.value?.items ?? [])
const addOpen = ref(false)

const grantees = useClientGranteesQuery(() => clientId)

const editOpen = ref(false)
const deleteOpen = ref(false)
const deleteClient = useDeleteClient(() => clientId)

async function confirmDelete(): Promise<void> {
  try {
    await deleteClient.mutateAsync()
    toast.success(t('clients.toast.deleted'))
    deleteOpen.value = false
    void router.replace({ name: 'clients' })
  } catch (caught) {
    toast.error(errorMessage(caught))
  }
}

const commentFor = ref<Credential | null>(null)
const commentOpen = computed({
  get: () => commentFor.value !== null,
  set: (open: boolean) => {
    if (!open) commentFor.value = null
  },
})
</script>

<template>
  <RouterLink
    :to="{ name: 'clients' }"
    class="client-detail-page__back"
  >
    <ArrowLeft
      :size="16"
      aria-hidden="true"
    />
    {{ t('clients.detail.back') }}
  </RouterLink>

  <p
    v-if="isPending"
    class="client-detail-page__muted"
  >
    {{ t('common.loading') }}
  </p>

  <BaseEmptyState
    v-else-if="isError || !client"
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

  <template v-else>
    <section class="client-detail-page__card client-detail-page__profile">
      <div class="client-detail-page__heading">
        <h1 class="client-detail-page__name">
          {{ client.full_name }}
        </h1>
        <dl class="client-detail-page__details">
          <div>
            <dt>{{ t('clients.columns.phone') }}</dt>
            <dd>{{ client.phone ?? t('common.notSet') }}</dd>
          </div>
          <div>
            <dt>{{ t('clients.columns.credentials') }}</dt>
            <dd>{{ client.credential_count }}</dd>
          </div>
          <div>
            <dt>{{ t('clients.detail.createdAt') }}</dt>
            <dd>{{ formatDateTime(client.created_at) }}</dd>
          </div>
        </dl>
      </div>
      <BaseButton
        variant="secondary"
        @click="editOpen = true"
      >
        <Pencil
          :size="16"
          aria-hidden="true"
        />
        {{ t('common.edit') }}
      </BaseButton>
    </section>

    <section class="client-detail-page__section">
      <h2 class="client-detail-page__section-title">
        {{ t('clients.detail.credentials') }}
      </h2>
      <div class="client-detail-page__toolbar">
        <BaseSearchInput
          v-model="search"
          :label="t('common.search')"
          :placeholder="t('clients.detail.credentialSearch')"
        />
        <BaseButton
          class="client-detail-page__add"
          @click="addOpen = true"
        >
          <Plus
            :size="16"
            aria-hidden="true"
          />
          {{ t('credentials.add') }}
        </BaseButton>
      </div>
      <BaseEmptyState
        v-if="!credentials.isPending.value && !credentialItems.length"
        :title="query.trim() ? t('common.nothingFound') : t('clients.detail.credentialsEmpty.title')"
        :text="query.trim() ? undefined : t('clients.detail.credentialsEmpty.text')"
      />
      <template v-else>
        <div class="client-detail-page__table-card">
          <table class="client-detail-page__table">
            <thead>
              <tr>
                <th scope="col">
                  {{ t('access.columns.source') }}
                </th>
                <th scope="col">
                  {{ t('credentials.columns.login') }}
                </th>
                <th scope="col">
                  {{ t('credentials.columns.client') }}
                </th>
                <th scope="col">
                  {{ t('credentials.columns.password') }}
                </th>
                <th scope="col">
                  {{ t('credentials.columns.changed') }}
                </th>
                <th scope="col">
                  <span class="visually-hidden">{{ t('credentials.columns.actions') }}</span>
                </th>
              </tr>
            </thead>
            <tbody>
              <CredentialTableRow
                v-for="credential in credentialItems"
                :key="credential.id"
                :credential="credential"
                show-source
                @open-comment="commentFor = $event"
              />
            </tbody>
          </table>
        </div>
        <BasePager
          v-model:offset="offset"
          :page-size="PAGE_SIZE"
          :total="credentials.data.value?.total ?? 0"
        />
      </template>
    </section>

    <section class="client-detail-page__section">
      <h2 class="client-detail-page__section-title">
        {{ t('clients.detail.grantees') }}
      </h2>
      <p class="client-detail-page__muted client-detail-page__lead">
        {{ t('clients.detail.granteesHint') }}
      </p>
      <BaseEmptyState
        v-if="!grantees.isPending.value && !grantees.data.value?.length"
        :title="t('clients.detail.granteesEmpty')"
      />
      <ul
        v-else
        class="client-detail-page__grantees"
      >
        <li
          v-for="grantee in grantees.data.value"
          :key="grantee.user.id"
          class="client-detail-page__grantee"
        >
          <RouterLink
            :to="{ name: 'user-detail', params: { userId: grantee.user.id } }"
            class="client-detail-page__grantee-name"
          >
            {{ grantee.user.full_name }}
          </RouterLink>
          <span class="client-detail-page__muted">
            {{ t('clients.detail.grantedAt', { date: formatDateTime(grantee.granted_at) }) }}
          </span>
        </li>
      </ul>
    </section>

    <section class="client-detail-page__card client-detail-page__danger">
      <div>
        <h2 class="client-detail-page__section-title">
          {{ t('clients.dangerZone.title') }}
        </h2>
        <p class="client-detail-page__muted">
          {{ t('clients.dangerZone.text') }}
        </p>
      </div>
      <BaseButton
        variant="danger"
        @click="deleteOpen = true"
      >
        <Trash2
          :size="16"
          aria-hidden="true"
        />
        {{ t('common.delete') }}
      </BaseButton>
    </section>

    <ClientFormDialog
      v-model:open="editOpen"
      :client="client"
      @saved="toast.success(t('clients.edit.success'))"
    />
    <CredentialFormDialog
      v-model:open="addOpen"
      :client-id="client.id"
      @created="toast.success(t('credentials.toast.created'))"
    />
    <BaseConfirmDialog
      v-model:open="deleteOpen"
      danger
      :title="t('clients.confirmDelete.title')"
      :text="t('clients.confirmDelete.text')"
      :confirm-label="t('clients.confirmDelete.confirm')"
      :confirm-text="client.full_name"
      :confirm-text-label="t('clients.confirmDelete.label')"
      :pending="deleteClient.isPending.value"
      @confirm="confirmDelete"
    />
    <CredentialCommentDialog
      v-if="commentFor"
      v-model:open="commentOpen"
      :credential="commentFor"
    />
  </template>
</template>

<style scoped>
.client-detail-page__toolbar {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: var(--space-3);
  margin-bottom: var(--space-4);
}

.client-detail-page__add {
  margin-left: auto;
}

.client-detail-page__back {
  display: inline-flex;
  align-items: center;
  gap: var(--space-2);
  margin-bottom: var(--space-5);
  color: var(--color-text-muted);
  text-decoration: none;
}

.client-detail-page__card {
  padding: var(--space-5);
  background: var(--color-card);
  border-radius: var(--radius-card);
}

.client-detail-page__profile {
  display: flex;
  flex-wrap: wrap;
  align-items: flex-start;
  justify-content: space-between;
  gap: var(--space-5);
}

.client-detail-page__heading {
  display: flex;
  flex-direction: column;
  gap: var(--space-4);
}

.client-detail-page__name {
  margin: 0;
  font-family: var(--font-display);
  font-size: var(--text-page-title);
  font-weight: 700;
  line-height: 1.1;
}

.client-detail-page__details {
  display: flex;
  flex-wrap: wrap;
  gap: var(--space-6);
  margin: 0;
}

.client-detail-page__details dt {
  font-size: var(--text-small);
  color: var(--color-text-muted);
}

.client-detail-page__details dd {
  margin: var(--space-1) 0 0;
}

.client-detail-page__section {
  margin-top: var(--space-6);
}

.client-detail-page__section-title {
  margin: 0 0 var(--space-3);
  font-family: var(--font-display);
  font-size: var(--text-section-title);
  font-weight: 600;
}

.client-detail-page__lead {
  margin-bottom: var(--space-3);
}

.client-detail-page__table-card {
  overflow-x: auto;
  padding: var(--space-2);
  background: var(--color-card);
  border-radius: var(--radius-card);
}

.client-detail-page__table {
  width: 100%;
  border-collapse: collapse;
}

.client-detail-page__table th {
  padding: var(--space-3) var(--space-4);
  font-size: var(--text-small);
  font-weight: 500;
  color: var(--color-text-muted);
  text-align: left;
}

.client-detail-page__grantees {
  display: flex;
  flex-direction: column;
  margin: 0;
  padding: var(--space-2) var(--space-4);
  border-radius: var(--radius-card);
  background: var(--color-card);
  list-style: none;
}

.client-detail-page__grantee {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: var(--space-3);
  min-height: var(--table-row-height);
}

.client-detail-page__grantee + .client-detail-page__grantee {
  border-top: 1px solid var(--color-divider);
}

.client-detail-page__grantee-name {
  color: var(--color-text);
  font-weight: 600;
  text-decoration: none;
}

.client-detail-page__danger {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  justify-content: space-between;
  gap: var(--space-4);
  margin-top: var(--space-6);
  border: 1.5px solid var(--color-danger-border);
}

.client-detail-page__danger .client-detail-page__section-title {
  color: var(--color-danger);
}

.client-detail-page__muted {
  margin: 0;
  color: var(--color-text-muted);
}
</style>
