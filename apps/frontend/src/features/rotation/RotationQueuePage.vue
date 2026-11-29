<script setup lang="ts">
import { computed } from 'vue'
import { useI18n } from 'vue-i18n'
import { RouterLink } from 'vue-router'

import type { RotationTaskStatus } from '@/api/types'
import BaseBadge from '@/components/BaseBadge.vue'
import BaseButton from '@/components/BaseButton.vue'
import BaseEmptyState from '@/components/BaseEmptyState.vue'
import BasePageHeader from '@/components/BasePageHeader.vue'
import BasePager from '@/components/BasePager.vue'
import BaseSearchInput from '@/components/BaseSearchInput.vue'
import BaseSegmentedControl from '@/components/BaseSegmentedControl.vue'
import BaseStatCard from '@/components/BaseStatCard.vue'
import { useDebouncedModel } from '@/composables/useDebouncedModel'
import { useErrorMessage } from '@/composables/useErrorMessage'
import { useListFilters } from '@/composables/useListFilters'
import RotationJobSummary from '@/features/rotation/RotationJobSummary.vue'
import RotationTaskTable from '@/features/rotation/RotationTaskTable.vue'
import { JOB_TONE } from '@/features/rotation/presentation'
import { useJobListQuery, useTaskListQuery } from '@/features/rotation/queries'
import { formatDateTime } from '@/utils/format'

const PAGE_SIZE = 50
const JOB_COUNT = 10
const TASK_STATUSES: readonly RotationTaskStatus[] = ['manual_required', 'done', 'cancelled']

const { t } = useI18n()
const errorMessage = useErrorMessage()

const { filters, offset, isFiltered, update, setOffset, reset } = useListFilters([
  'q',
  'status',
] as const)
const search = useDebouncedModel(
  () => filters.value.q,
  (q) => update({ q }),
)

const status = computed<RotationTaskStatus>(() =>
  (TASK_STATUSES as readonly string[]).includes(filters.value.status)
    ? (filters.value.status as RotationTaskStatus)
    : 'manual_required',
)
const statusModel = computed({
  get: () => status.value,
  set: (value: string) => update({ status: value === 'manual_required' ? '' : value }),
})
const statusOptions = computed(() =>
  TASK_STATUSES.map((value) => ({ value, label: t(`rotation.taskStatus.${value}`) })),
)

const { data, isPending, isError, error, refetch } = useTaskListQuery(() => ({
  status: status.value,
  q: filters.value.q.trim() || undefined,
  limit: PAGE_SIZE,
  offset: offset.value,
}))
const tasks = computed(() => data.value?.items ?? [])

const jobs = useJobListQuery({ limit: JOB_COUNT, offset: 0 })
</script>

<template>
  <BasePageHeader
    :title="t('rotation.title')"
    :subtitle="t('rotation.subtitle')"
  />

  <div class="rotation-queue-page__stats">
    <BaseStatCard
      :label="t('rotation.stats.open')"
      :value="data?.open_total ?? 0"
      tone="amber"
    />
  </div>

  <div class="rotation-queue-page__filters">
    <BaseSegmentedControl
      v-model="statusModel"
      :options="statusOptions"
      :label="t('rotation.columns.status')"
    />
    <BaseSearchInput
      v-model="search"
      :label="t('common.search')"
      :placeholder="t('rotation.searchPlaceholder')"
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
    class="rotation-queue-page__muted"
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
    v-else-if="!tasks.length"
    :title="isFiltered ? t('common.nothingFound') : t('rotation.empty.title')"
    :text="isFiltered ? undefined : t('rotation.empty.text')"
  />

  <template v-else>
    <RotationTaskTable :tasks="tasks" />
    <BasePager
      :offset="offset"
      :page-size="PAGE_SIZE"
      :total="data?.total ?? 0"
      @update:offset="setOffset"
    />
  </template>

  <section
    v-if="jobs.data.value?.items.length"
    class="rotation-queue-page__jobs"
  >
    <h2 class="rotation-queue-page__section-title">
      {{ t('rotation.jobs.title') }}
    </h2>
    <ul class="rotation-queue-page__job-list">
      <li
        v-for="job in jobs.data.value.items"
        :key="job.id"
      >
        <RouterLink
          :to="{ name: 'rotation-job', params: { jobId: job.id } }"
          class="rotation-queue-page__job"
        >
          <RotationJobSummary :job="job" />
          <span class="rotation-queue-page__job-meta">
            <BaseBadge :tone="JOB_TONE[job.status]">
              {{ t(`rotation.jobStatus.${job.status}`) }}
            </BaseBadge>
            <span class="rotation-queue-page__muted">{{ formatDateTime(job.created_at) }}</span>
          </span>
        </RouterLink>
      </li>
    </ul>
  </section>
</template>

<style scoped>
.rotation-queue-page__stats {
  display: flex;
  gap: var(--space-3);
  margin-bottom: var(--space-5);
}

.rotation-queue-page__filters {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: var(--space-3);
  margin-bottom: var(--space-4);
}

.rotation-queue-page__jobs {
  margin-top: var(--space-6);
}

.rotation-queue-page__section-title {
  margin: 0 0 var(--space-3);
  font-family: var(--font-display);
  font-size: var(--text-section-title);
  font-weight: 600;
}

.rotation-queue-page__job-list {
  display: flex;
  flex-direction: column;
  margin: 0;
  padding: var(--space-2) var(--space-4);
  border-radius: var(--radius-card);
  background: var(--color-card);
  list-style: none;
}

.rotation-queue-page__job-list li + li {
  border-top: 1px solid var(--color-divider);
}

.rotation-queue-page__job {
  display: grid;
  grid-template-columns: minmax(0, 1fr) auto;
  align-items: center;
  gap: var(--space-5);
  min-height: var(--table-row-height);
  color: var(--color-text);
  text-decoration: none;
}

.rotation-queue-page__job-meta {
  display: flex;
  align-items: center;
  gap: var(--space-3);
}

.rotation-queue-page__muted {
  margin: 0;
  font-size: var(--text-small);
  color: var(--color-text-muted);
}
</style>
