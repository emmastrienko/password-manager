<script setup lang="ts">
import { Plus } from '@lucide/vue'
import { computed, ref, watch } from 'vue'
import { useI18n } from 'vue-i18n'

import type { Credential } from '@/api/types'
import BaseButton from '@/components/BaseButton.vue'
import BaseComboboxSelect from '@/components/BaseComboboxSelect.vue'
import BaseEmptyState from '@/components/BaseEmptyState.vue'
import BasePager from '@/components/BasePager.vue'
import BaseSearchInput from '@/components/BaseSearchInput.vue'
import BaseStatCard from '@/components/BaseStatCard.vue'
import { useDebouncedModel } from '@/composables/useDebouncedModel'
import { useErrorMessage } from '@/composables/useErrorMessage'
import { useToastStore } from '@/composables/useToastStore'
import CredentialAccessDialog from '@/features/access/CredentialAccessDialog.vue'
import CredentialCommentDialog from '@/features/credentials/CredentialCommentDialog.vue'
import CredentialFormDialog from '@/features/credentials/CredentialFormDialog.vue'
import CredentialTableRow from '@/features/credentials/CredentialTableRow.vue'
import { useCredentialListQuery } from '@/features/credentials/queries'

/**
 * ТЗ page 4: the accounts of one source with counters (passwords, people with access) that
 * follow the filters, search, a user filter, paging, and the add/comment/access dialogs.
 */
const { sourceId } = defineProps<{ sourceId: string }>()

const PAGE_SIZE = 50

const { t } = useI18n()
const toast = useToastStore()
const errorMessage = useErrorMessage()

const query = ref('')
const userId = ref('')
const offset = ref(0)
const search = useDebouncedModel(
  () => query.value,
  (value) => {
    query.value = value
    offset.value = 0
  },
)
watch(
  () => sourceId,
  () => {
    query.value = ''
    userId.value = ''
    offset.value = 0
  },
)
watch(userId, () => (offset.value = 0))

const { data, isPending, isError, error, refetch } = useCredentialListQuery(
  () => sourceId,
  () => ({
    q: query.value.trim() || undefined,
    user_id: userId.value || undefined,
    limit: PAGE_SIZE,
    offset: offset.value,
  }),
)

const credentials = computed(() => data.value?.items ?? [])
const total = computed(() => data.value?.total ?? 0)
const isFiltered = computed(() => query.value.trim() !== '' || userId.value !== '')
const userOptions = computed(() => [
  { value: '', label: t('credentials.allUsers') },
  ...(data.value?.users ?? []).map((user) => ({ value: user.id, label: user.full_name })),
])

function resetFilters(): void {
  search.value = ''
  query.value = ''
  userId.value = ''
}

const accessFor = ref<Credential | null>(null)
const accessOpen = computed({
  get: () => accessFor.value !== null,
  set: (open: boolean) => {
    if (!open) accessFor.value = null
  },
})

const createOpen = ref(false)
const commentFor = ref<Credential | null>(null)
const commentOpen = computed({
  get: () => commentFor.value !== null,
  set: (open: boolean) => {
    if (!open) commentFor.value = null
  },
})
</script>

<template>
  <div class="credential-table__stats">
    <BaseStatCard
      :label="t('credentials.stats.credentials')"
      :value="total"
      tone="blue"
    />
    <BaseStatCard
      :label="t('credentials.stats.users')"
      :value="data?.user_total ?? 0"
      tone="purple"
    />
  </div>

  <div class="credential-table__toolbar">
    <BaseSearchInput
      v-model="search"
      :label="t('common.search')"
      :placeholder="t('credentials.searchPlaceholder')"
    />
    <BaseComboboxSelect
      v-model="userId"
      :label="t('credentials.userFilter')"
      :options="userOptions"
    />
    <BaseButton
      v-if="isFiltered"
      variant="secondary"
      @click="resetFilters"
    >
      {{ t('common.resetFilters') }}
    </BaseButton>
    <BaseButton
      class="credential-table__add"
      @click="createOpen = true"
    >
      <Plus
        :size="16"
        aria-hidden="true"
      />
      {{ t('credentials.add') }}
    </BaseButton>
  </div>

  <p
    v-if="isPending"
    class="credential-table__muted"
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
    v-else-if="!credentials.length"
    :title="isFiltered ? t('common.nothingFound') : t('credentials.empty.title')"
    :text="isFiltered ? undefined : t('credentials.empty.text')"
  />

  <template v-else>
    <div class="credential-table__card">
      <table class="credential-table__table">
        <thead>
          <tr>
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
              {{ t('credentials.columns.access') }}
            </th>
            <th
              scope="col"
              class="credential-table__actions-head"
            >
              <span class="visually-hidden">{{ t('credentials.columns.actions') }}</span>
            </th>
          </tr>
        </thead>
        <tbody>
          <CredentialTableRow
            v-for="credential in credentials"
            :key="credential.id"
            :credential="credential"
            :user-count="credential.user_count"
            @open-comment="commentFor = $event"
            @open-access="accessFor = $event"
          />
        </tbody>
      </table>
    </div>

    <BasePager
      v-model:offset="offset"
      :page-size="PAGE_SIZE"
      :total="total"
    />
  </template>

  <CredentialFormDialog
    v-model:open="createOpen"
    :source-id="sourceId"
    @created="toast.success(t('credentials.toast.created'))"
  />
  <CredentialAccessDialog
    v-if="accessFor"
    v-model:open="accessOpen"
    :credential="accessFor"
  />
  <CredentialCommentDialog
    v-if="commentFor"
    v-model:open="commentOpen"
    :credential="commentFor"
  />
</template>

<style scoped>
.credential-table__stats {
  display: flex;
  flex-wrap: wrap;
  gap: var(--space-3);
  margin-bottom: var(--space-4);
}

.credential-table__toolbar {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: var(--space-3);
  margin-bottom: var(--space-4);
}

.credential-table__add {
  margin-left: auto;
}

.credential-table__card {
  overflow-x: auto;
  padding: var(--space-2);
  background: var(--color-card);
  border-radius: var(--radius-card);
}

.credential-table__table {
  width: 100%;
  border-collapse: collapse;
}

.credential-table__table th {
  padding: var(--space-3) var(--space-4);
  font-size: var(--text-small);
  font-weight: 500;
  color: var(--color-text-muted);
  text-align: left;
}

.credential-table__muted {
  color: var(--color-text-muted);
}

</style>
