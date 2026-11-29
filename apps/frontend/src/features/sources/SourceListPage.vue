<script setup lang="ts">
import { Plus } from '@lucide/vue'
import { computed, ref } from 'vue'
import { useI18n } from 'vue-i18n'
import { RouterLink, useRouter } from 'vue-router'

import type { Source } from '@/api/types'
import BaseBadge from '@/components/BaseBadge.vue'
import BaseButton from '@/components/BaseButton.vue'
import BaseEmptyState from '@/components/BaseEmptyState.vue'
import BasePageHeader from '@/components/BasePageHeader.vue'
import BasePager from '@/components/BasePager.vue'
import BaseSearchInput from '@/components/BaseSearchInput.vue'
import BaseStatCard from '@/components/BaseStatCard.vue'
import { useDebouncedModel } from '@/composables/useDebouncedModel'
import { useErrorMessage } from '@/composables/useErrorMessage'
import { useListFilters } from '@/composables/useListFilters'
import { useToastStore } from '@/composables/useToastStore'
import MyCredentialList from '@/features/access/MyCredentialList.vue'
import { useAuthStore } from '@/features/auth/useAuthStore'
import SourceFormDialog from '@/features/sources/SourceFormDialog.vue'
import SourceLogo from '@/features/sources/SourceLogo.vue'
import { useSourceListQuery } from '@/features/sources/queries'
import { displayHost } from '@/utils/format'

const PAGE_SIZE = 50

const { t } = useI18n()
const router = useRouter()
const auth = useAuthStore()
const toast = useToastStore()
const errorMessage = useErrorMessage()

const { filters, offset, isFiltered, update, setOffset, reset } = useListFilters(['q'] as const)
const search = useDebouncedModel(
  () => filters.value.q,
  (q) => update({ q }),
)

// Admins manage sources; regular users see the passwords granted to them instead.
const { data, isPending, isError, error, refetch } = useSourceListQuery(
  () => ({ q: filters.value.q.trim() || undefined, limit: PAGE_SIZE, offset: offset.value }),
  () => auth.isAdmin,
)

const sources = computed(() => data.value?.items ?? [])
const total = computed(() => data.value?.total ?? 0)
const createOpen = ref(false)

function onCreated(source: Source): void {
  toast.success(t('sources.toast.created'))
  void router.push({ name: 'source-detail', params: { sourceId: source.id } })
}

function openSource(id: string): void {
  void router.push({ name: 'source-detail', params: { sourceId: id } })
}
</script>

<template>
  <BasePageHeader
    :title="t('sources.title')"
    :subtitle="t('sources.subtitle')"
  >
    <template
      v-if="auth.isAdmin"
      #actions
    >
      <BaseButton @click="createOpen = true">
        <Plus
          :size="16"
          aria-hidden="true"
        />
        {{ t('sources.add') }}
      </BaseButton>
    </template>
  </BasePageHeader>

  <MyCredentialList v-if="!auth.isAdmin" />

  <template v-else>
    <div class="source-list-page__stats">
      <BaseStatCard
        :label="t('sources.stats.sources')"
        :value="total"
        tone="blue"
      />
      <BaseStatCard
        :label="t('sources.stats.credentials')"
        :value="data?.credential_total ?? 0"
        tone="blue"
      />
    </div>

    <div class="source-list-page__filters">
      <BaseSearchInput
        v-model="search"
        :label="t('common.search')"
        :placeholder="t('sources.searchPlaceholder')"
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
      class="source-list-page__note"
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
      v-else-if="!sources.length"
      :title="isFiltered ? t('common.nothingFound') : t('sources.empty.title')"
      :text="isFiltered ? undefined : t('sources.empty.text')"
    />

    <template v-else>
      <div class="source-list-page__table-card">
        <table class="source-list-page__table">
          <thead>
            <tr>
              <th scope="col">
                <span class="visually-hidden">{{ t('sources.columns.logo') }}</span>
              </th>
              <th scope="col">
                {{ t('sources.columns.name') }}
              </th>
              <th scope="col">
                {{ t('sources.columns.url') }}
              </th>
              <th scope="col">
                {{ t('sources.columns.credentials') }}
              </th>
            </tr>
          </thead>
          <tbody>
            <tr
              v-for="source in sources"
              :key="source.id"
              class="source-list-page__row"
              @click="openSource(source.id)"
            >
              <td class="source-list-page__logo-cell">
                <SourceLogo :source="source" />
              </td>
              <td>
                <RouterLink
                  :to="{ name: 'source-detail', params: { sourceId: source.id } }"
                  class="source-list-page__name"
                  @click.stop
                >
                  {{ source.name }}
                </RouterLink>
              </td>
              <td class="source-list-page__muted">
                {{ displayHost(source.url) ?? t('common.notSet') }}
              </td>
              <td>
                <BaseBadge tone="blue">
                  {{ source.credential_count }}
                </BaseBadge>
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

    <SourceFormDialog
      v-model:open="createOpen"
      @saved="onCreated"
    />
  </template>
</template>

<style scoped>
.source-list-page__stats {
  display: flex;
  gap: var(--space-3);
  margin-bottom: var(--space-5);
}

.source-list-page__filters {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: var(--space-3);
  margin-bottom: var(--space-4);
}

.source-list-page__table-card {
  overflow-x: auto;
  padding: var(--space-2);
  background: var(--color-card);
  border-radius: var(--radius-card);
}

.source-list-page__table {
  width: 100%;
  border-collapse: collapse;
}

.source-list-page__table th {
  padding: var(--space-3) var(--space-4);
  font-size: var(--text-small);
  font-weight: 500;
  color: var(--color-text-muted);
  text-align: left;
}

.source-list-page__table td {
  height: var(--table-row-height);
  padding: 0 var(--space-4);
  border-top: 1px solid var(--color-divider);
}

.source-list-page__row {
  cursor: pointer;
}

.source-list-page__row:hover td {
  background: var(--color-panel);
}

.source-list-page__logo-cell {
  width: calc(var(--avatar-size) + 2 * var(--space-4));
}

.source-list-page__name {
  color: var(--color-text);
  font-weight: 600;
  text-decoration: none;
}

.source-list-page__muted,
.source-list-page__note {
  color: var(--color-text-muted);
}

</style>
