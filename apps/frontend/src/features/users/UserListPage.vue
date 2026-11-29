<script setup lang="ts">
import { Plus } from '@lucide/vue'
import { computed, ref } from 'vue'
import { useI18n } from 'vue-i18n'
import { RouterLink, useRouter } from 'vue-router'

import type { UserCreated } from '@/api/types'
import BaseBadge from '@/components/BaseBadge.vue'
import BaseButton from '@/components/BaseButton.vue'
import BaseComboboxSelect from '@/components/BaseComboboxSelect.vue'
import BaseEmptyState from '@/components/BaseEmptyState.vue'
import BasePageHeader from '@/components/BasePageHeader.vue'
import BaseSearchInput from '@/components/BaseSearchInput.vue'
import BaseStatCard from '@/components/BaseStatCard.vue'
import { useDebouncedModel } from '@/composables/useDebouncedModel'
import { useErrorMessage } from '@/composables/useErrorMessage'
import { useListFilters } from '@/composables/useListFilters'
import TemporaryPasswordDialog from '@/features/users/TemporaryPasswordDialog.vue'
import UserAvatar from '@/features/users/UserAvatar.vue'
import UserFormDialog from '@/features/users/UserFormDialog.vue'
import { isUserStatus, STATUS_TONE, USER_STATUSES } from '@/features/users/presentation'
import { useClientOptions } from '@/features/clients/queries'
import { useSourceOptions } from '@/features/sources/queries'
import { useUserListQuery } from '@/features/users/queries'

const PAGE_SIZE = 50

const { t } = useI18n()
const router = useRouter()
const errorMessage = useErrorMessage()

const { filters, offset, isFiltered, update, setOffset, reset } = useListFilters([
  'q',
  'client',
  'source',
  'status',
] as const)

const search = useDebouncedModel(
  () => filters.value.q,
  (q) => update({ q }),
)
const status = computed({
  get: () => filters.value.status,
  set: (value: string) => update({ status: value }),
})

// ТЗ 7.2: who can see a password of this client / source.
const client = computed({
  get: () => filters.value.client,
  set: (value: string) => update({ client: value }),
})
const source = computed({
  get: () => filters.value.source,
  set: (value: string) => update({ source: value }),
})
const clientOptions = useClientOptions()
const sourceOptions = useSourceOptions()
const clientFilterOptions = computed(() => [
  { value: '', label: t('access.grant.allClients') },
  ...clientOptions.value,
])
const sourceFilterOptions = computed(() => [
  { value: '', label: t('sources.allSources') },
  ...sourceOptions.value,
])

const statusOptions = computed(() => [
  { value: '', label: t('users.allStatuses') },
  ...USER_STATUSES.map((value) => ({ value, label: t(`users.status.${value}`) })),
])

const { data, isPending, isError, error, refetch } = useUserListQuery(() => ({
  q: filters.value.q.trim() || undefined,
  status: isUserStatus(filters.value.status) ? filters.value.status : undefined,
  client_id: filters.value.client || undefined,
  source_id: filters.value.source || undefined,
  limit: PAGE_SIZE,
  offset: offset.value,
}))

const users = computed(() => data.value?.items ?? [])
const total = computed(() => data.value?.total ?? 0)
const range = computed(() => ({
  from: total.value ? offset.value + 1 : 0,
  to: Math.min(offset.value + PAGE_SIZE, total.value),
  total: total.value,
}))

const createOpen = ref(false)
const created = ref<UserCreated | null>(null)
const passwordOpen = ref(false)

function onCreated(result: UserCreated): void {
  created.value = result
  passwordOpen.value = true
}

function openUser(id: string): void {
  void router.push({ name: 'user-detail', params: { userId: id } })
}
</script>

<template>
  <BasePageHeader
    :title="t('users.title')"
    :subtitle="t('users.subtitle')"
  >
    <template #actions>
      <BaseButton @click="createOpen = true">
        <Plus
          :size="16"
          aria-hidden="true"
        />
        {{ t('users.add') }}
      </BaseButton>
    </template>
  </BasePageHeader>

  <div class="user-list-page__stats">
    <BaseStatCard
      :label="t('users.stats.users')"
      :value="total"
      tone="purple"
    />
  </div>

  <div class="user-list-page__filters">
    <BaseSearchInput
      v-model="search"
      :label="t('common.search')"
      :placeholder="t('users.searchPlaceholder')"
    />
    <BaseComboboxSelect
      v-model="client"
      :label="t('users.clientFilter')"
      :options="clientFilterOptions"
    />
    <BaseComboboxSelect
      v-model="source"
      :label="t('users.sourceFilter')"
      :options="sourceFilterOptions"
    />
    <BaseComboboxSelect
      v-model="status"
      :label="t('users.statusFilter')"
      :options="statusOptions"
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
    class="user-list-page__note"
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
    v-else-if="!users.length"
    :title="isFiltered ? t('common.nothingFound') : t('users.empty.title')"
    :text="isFiltered ? undefined : t('users.empty.text')"
  />

  <template v-else>
    <div class="user-list-page__table-card">
      <table class="user-list-page__table">
        <thead>
          <tr>
            <th scope="col">
              <span class="visually-hidden">{{ t('users.columns.photo') }}</span>
            </th>
            <th scope="col">
              {{ t('users.columns.fullName') }}
            </th>
            <th scope="col">
              {{ t('users.columns.phone') }}
            </th>
            <th scope="col">
              {{ t('users.columns.clients') }}
            </th>
            <th scope="col">
              {{ t('users.columns.sources') }}
            </th>
            <th scope="col">
              {{ t('users.columns.credentials') }}
            </th>
            <th scope="col">
              {{ t('users.columns.status') }}
            </th>
          </tr>
        </thead>
        <tbody>
          <tr
            v-for="user in users"
            :key="user.id"
            class="user-list-page__row"
            @click="openUser(user.id)"
          >
            <td class="user-list-page__avatar-cell">
              <UserAvatar :user="user" />
            </td>
            <td>
              <RouterLink
                :to="{ name: 'user-detail', params: { userId: user.id } }"
                class="user-list-page__name"
                @click.stop
              >
                {{ user.full_name }}
              </RouterLink>
              <span
                v-if="user.role === 'admin'"
                class="user-list-page__role"
              >{{ t('users.role.admin') }}</span>
              <span class="user-list-page__login">{{ user.login }}</span>
            </td>
            <td>{{ user.phone ?? t('common.notSet') }}</td>
            <!-- Admins see everything; counts are about what was granted. -->
            <td>
              <BaseBadge tone="purple">
                {{ user.client_count }}
              </BaseBadge>
            </td>
            <td>
              <BaseBadge tone="blue">
                {{ user.source_count }}
              </BaseBadge>
            </td>
            <td>
              <BaseBadge tone="blue">
                {{ user.credential_count }}
              </BaseBadge>
            </td>
            <td>
              <BaseBadge :tone="STATUS_TONE[user.status]">
                {{ t(`users.status.${user.status}`) }}
              </BaseBadge>
            </td>
          </tr>
        </tbody>
      </table>
    </div>

    <nav
      v-if="total > PAGE_SIZE"
      class="user-list-page__pager"
      :aria-label="t('common.pagination')"
    >
      <span class="user-list-page__note">{{ t('common.pageInfo', range) }}</span>
      <BaseButton
        variant="secondary"
        :disabled="offset === 0"
        @click="setOffset(offset - PAGE_SIZE)"
      >
        {{ t('common.prev') }}
      </BaseButton>
      <BaseButton
        variant="secondary"
        :disabled="offset + PAGE_SIZE >= total"
        @click="setOffset(offset + PAGE_SIZE)"
      >
        {{ t('common.next') }}
      </BaseButton>
    </nav>
  </template>

  <UserFormDialog
    v-model:open="createOpen"
    @created="onCreated"
  />
  <TemporaryPasswordDialog
    v-if="created"
    v-model:open="passwordOpen"
    :password="created.temporary_password"
  />
</template>

<style scoped>
.user-list-page__stats {
  display: flex;
  gap: var(--space-3);
  margin-bottom: var(--space-5);
}

.user-list-page__filters {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: var(--space-3);
  margin-bottom: var(--space-4);
}

.user-list-page__table-card {
  overflow-x: auto;
  background: var(--color-card);
  border-radius: var(--radius-card);
}

.user-list-page__table {
  width: 100%;
  border-collapse: collapse;
}

.user-list-page__table th {
  padding: var(--space-3) var(--space-4);
  font-size: var(--text-small);
  font-weight: 500;
  color: var(--color-text-muted);
  text-align: left;
}

.user-list-page__table td {
  height: var(--table-row-height);
  padding: 0 var(--space-4);
  border-top: 1px solid var(--color-divider);
}

.user-list-page__row {
  cursor: pointer;
}

.user-list-page__row:hover td {
  background: var(--color-panel);
}

.user-list-page__avatar-cell {
  width: calc(var(--avatar-size) + 2 * var(--space-4));
}

.user-list-page__name {
  color: var(--color-text);
  font-weight: 600;
  text-decoration: none;
}

/* Login under the name, so the row keeps the counts the spec asks for. */
.user-list-page__login {
  display: block;
  font-family: var(--font-mono);
  font-size: var(--text-small);
  color: var(--color-text-muted);
}

.user-list-page__role {
  margin-left: var(--space-2);
  font-size: var(--text-small);
  color: var(--color-purple-text);
}

.user-list-page__note {
  color: var(--color-text-muted);
}

.user-list-page__pager {
  display: flex;
  align-items: center;
  justify-content: flex-end;
  gap: var(--space-2);
  margin-top: var(--space-4);
}
</style>
