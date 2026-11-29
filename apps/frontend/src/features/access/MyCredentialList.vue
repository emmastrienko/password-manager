<script setup lang="ts">
import { computed, ref } from 'vue'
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
import { useListFilters } from '@/composables/useListFilters'
import { useMyCredentialsQuery } from '@/features/access/queries'
import CredentialCommentDialog from '@/features/credentials/CredentialCommentDialog.vue'
import CredentialTableRow from '@/features/credentials/CredentialTableRow.vue'

/**
 * The passwords granted to a regular user (US-05…07): search, a source filter, and
 * counters that follow the filters. Read-only: show, copy and read the comment.
 */
const PAGE_SIZE = 50

const { t } = useI18n()
const errorMessage = useErrorMessage()

const { filters, offset, isFiltered, update, setOffset, reset } = useListFilters([
  'q',
  'source',
] as const)
const search = useDebouncedModel(
  () => filters.value.q,
  (q) => update({ q }),
)
const source = computed({
  get: () => filters.value.source,
  set: (value: string) => update({ source: value }),
})

const { data, isPending, isError, error, refetch } = useMyCredentialsQuery(() => ({
  q: filters.value.q.trim() || undefined,
  source_id: filters.value.source || undefined,
  limit: PAGE_SIZE,
  offset: offset.value,
}))

const credentials = computed(() => data.value?.items ?? [])
const total = computed(() => data.value?.total ?? 0)
const sourceOptions = computed(() => [
  { value: '', label: t('common.all') },
  ...(data.value?.sources ?? []).map((item) => ({ value: item.id, label: item.name })),
])

const commentFor = ref<Credential | null>(null)
const commentOpen = computed({
  get: () => commentFor.value !== null,
  set: (open: boolean) => {
    if (!open) commentFor.value = null
  },
})
</script>

<template>
  <div class="my-credential-list__stats">
    <BaseStatCard
      :label="t('sources.stats.sources')"
      :value="data?.source_total ?? 0"
      tone="blue"
    />
    <BaseStatCard
      :label="t('sources.stats.credentials')"
      :value="total"
      tone="blue"
    />
  </div>

  <div class="my-credential-list__filters">
    <BaseSearchInput
      v-model="search"
      :label="t('common.search')"
      :placeholder="t('access.mine.searchPlaceholder')"
    />
    <BaseComboboxSelect
      v-model="source"
      :options="sourceOptions"
      :label="t('access.mine.sourceFilter')"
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
    class="my-credential-list__muted"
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
    :title="isFiltered ? t('common.nothingFound') : t('sources.noAccess.title')"
    :text="isFiltered ? undefined : t('sources.noAccess.text')"
  />

  <template v-else>
    <div class="my-credential-list__card">
      <table class="my-credential-list__table">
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
            v-for="credential in credentials"
            :key="credential.id"
            :credential="credential"
            show-source
            readonly
            @open-comment="commentFor = $event"
          />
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

  <CredentialCommentDialog
    v-if="commentFor"
    v-model:open="commentOpen"
    :credential="commentFor"
    readonly
  />
</template>

<style scoped>
.my-credential-list__stats {
  display: flex;
  gap: var(--space-3);
  margin-bottom: var(--space-5);
}

.my-credential-list__filters {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: var(--space-3);
  margin-bottom: var(--space-4);
}

.my-credential-list__card {
  overflow-x: auto;
  padding: var(--space-2);
  background: var(--color-card);
  border-radius: var(--radius-card);
}

.my-credential-list__table {
  width: 100%;
  border-collapse: collapse;
}

.my-credential-list__table th {
  padding: var(--space-3) var(--space-4);
  font-size: var(--text-small);
  font-weight: 500;
  color: var(--color-text-muted);
  text-align: left;
}

.my-credential-list__muted {
  color: var(--color-text-muted);
}
</style>
