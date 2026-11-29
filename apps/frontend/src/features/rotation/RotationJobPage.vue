<script setup lang="ts">
import { ArrowLeft } from '@lucide/vue'
import { computed } from 'vue'
import { useI18n } from 'vue-i18n'
import { RouterLink } from 'vue-router'

import BaseBadge from '@/components/BaseBadge.vue'
import BaseButton from '@/components/BaseButton.vue'
import BaseEmptyState from '@/components/BaseEmptyState.vue'
import { useErrorMessage } from '@/composables/useErrorMessage'
import RotationJobSummary from '@/features/rotation/RotationJobSummary.vue'
import RotationTaskTable from '@/features/rotation/RotationTaskTable.vue'
import { JOB_TONE } from '@/features/rotation/presentation'
import { useJobQuery } from '@/features/rotation/queries'
import { formatDateTime } from '@/utils/format'

/** US-21: the state of every password in one rotation (e.g. an offboarding). */
const { jobId } = defineProps<{ jobId: string }>()

const { t } = useI18n()
const errorMessage = useErrorMessage()

const { data: job, isPending, isError, error, refetch } = useJobQuery(() => jobId)

const details = computed(() => {
  if (!job.value) return []
  const { progress } = job.value
  return [
    { label: t('rotation.detail.initiatedBy'), value: job.value.initiated_by?.full_name ?? '—' },
    { label: t('rotation.detail.createdAt'), value: formatDateTime(job.value.created_at) ?? '' },
    { label: t('rotation.taskStatus.done'), value: progress.done },
    { label: t('rotation.taskStatus.manual_required'), value: progress.manual_required },
    { label: t('rotation.taskStatus.cancelled'), value: progress.cancelled },
  ]
})
</script>

<template>
  <RouterLink
    :to="{ name: 'rotation' }"
    class="rotation-job-page__back"
  >
    <ArrowLeft
      :size="16"
      aria-hidden="true"
    />
    {{ t('rotation.title') }}
  </RouterLink>

  <p
    v-if="isPending"
    class="rotation-job-page__muted"
  >
    {{ t('common.loading') }}
  </p>

  <BaseEmptyState
    v-else-if="isError || !job"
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
    <section class="rotation-job-page__card">
      <div class="rotation-job-page__heading">
        <h1 class="rotation-job-page__title">
          {{ t(`rotation.trigger.${job.trigger}`) }}
        </h1>
        <BaseBadge :tone="JOB_TONE[job.status]">
          {{ t(`rotation.jobStatus.${job.status}`) }}
        </BaseBadge>
      </div>
      <RotationJobSummary :job="job" />
      <dl class="rotation-job-page__details">
        <div
          v-for="item in details"
          :key="item.label"
        >
          <dt>{{ item.label }}</dt>
          <dd>{{ item.value }}</dd>
        </div>
      </dl>
      <p
        v-if="job.target_user"
        class="rotation-job-page__muted"
      >
        <RouterLink :to="{ name: 'user-detail', params: { userId: job.target_user.id } }">
          {{ job.target_user.full_name }}
        </RouterLink>
      </p>
      <p
        v-if="job.skipped_count"
        class="rotation-job-page__muted"
      >
        {{ t('rotation.detail.skipped', { count: job.skipped_count }) }}
      </p>
    </section>

    <section class="rotation-job-page__section">
      <BaseEmptyState
        v-if="!job.tasks.length"
        :title="t('rotation.detail.noTasks')"
      />
      <RotationTaskTable
        v-else
        :tasks="job.tasks"
      />
    </section>
  </template>
</template>

<style scoped>
.rotation-job-page__back {
  display: inline-flex;
  align-items: center;
  gap: var(--space-2);
  margin-bottom: var(--space-5);
  color: var(--color-text-muted);
  text-decoration: none;
}

.rotation-job-page__card {
  display: flex;
  flex-direction: column;
  gap: var(--space-4);
  padding: var(--space-5);
  background: var(--color-card);
  border-radius: var(--radius-card);
}

.rotation-job-page__heading {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: var(--space-3);
}

.rotation-job-page__title {
  margin: 0;
  font-family: var(--font-display);
  font-size: var(--text-page-title);
  font-weight: 700;
  line-height: 1.1;
}

.rotation-job-page__details {
  display: flex;
  flex-wrap: wrap;
  gap: var(--space-6);
  margin: 0;
}

.rotation-job-page__details dt {
  font-size: var(--text-small);
  color: var(--color-text-muted);
}

.rotation-job-page__details dd {
  margin: var(--space-1) 0 0;
}

.rotation-job-page__section {
  margin-top: var(--space-6);
}

.rotation-job-page__muted {
  margin: 0;
  color: var(--color-text-muted);
}
</style>
