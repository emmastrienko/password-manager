<script setup lang="ts">
import { ArrowLeft } from '@lucide/vue'
import { computed } from 'vue'
import { useI18n } from 'vue-i18n'
import { RouterLink, type RouteLocationRaw } from 'vue-router'

import BaseBadge from '@/components/BaseBadge.vue'
import BaseButton from '@/components/BaseButton.vue'
import BaseEmptyState from '@/components/BaseEmptyState.vue'
import BaseStatCard from '@/components/BaseStatCard.vue'
import { useErrorMessage } from '@/composables/useErrorMessage'
import RotationProgress from '@/features/rotation/RotationProgress.vue'
import RotationTaskTable from '@/features/rotation/RotationTaskTable.vue'
import { JOB_TONE } from '@/features/rotation/presentation'
import { useJobQuery } from '@/features/rotation/queries'
import { formatDateTime } from '@/utils/format'

/** US-21: the state of every password in one rotation (e.g. an offboarding). */
const { jobId } = defineProps<{ jobId: string }>()

const { t } = useI18n()
const errorMessage = useErrorMessage()

const { data: job, isPending, isError, error, refetch } = useJobQuery(() => jobId)

/** Who or what the job is about, linked: "Звільнення: [Іван Петренко]". */
const target = computed<{ name: string; to: RouteLocationRaw } | null>(() => {
  if (job.value?.target_user) {
    const user = job.value.target_user
    return { name: user.full_name, to: { name: 'user-detail', params: { userId: user.id } } }
  }
  if (job.value?.target_source) {
    const source = job.value.target_source
    return { name: source.name, to: { name: 'source-detail', params: { sourceId: source.id } } }
  }
  return null
})

// "Звільнення:" with the colon attached; the linked name follows after a space.
const heading = computed(() => {
  if (!job.value) return ''
  const trigger = t(`rotation.trigger.${job.value.trigger}`)
  return target.value ? `${trigger}:` : trigger
})

const meta = computed(() =>
  job.value
    ? t('rotation.detail.meta', {
        name: job.value.initiated_by?.full_name ?? '—',
        date: formatDateTime(job.value.created_at) ?? '',
      })
    : '',
)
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
    <header class="rotation-job-page__header">
      <div class="rotation-job-page__heading">
        <h1 class="rotation-job-page__title">
          {{ heading }}
          <template v-if="target">
            <RouterLink
              :to="target.to"
              class="rotation-job-page__target"
            >
              {{ target.name }}
            </RouterLink>
          </template>
        </h1>
        <BaseBadge :tone="JOB_TONE[job.status]">
          {{ t(`rotation.jobStatus.${job.status}`) }}
        </BaseBadge>
      </div>
      <p class="rotation-job-page__muted">
        {{ meta }}
      </p>
      <RotationProgress
        :job="job"
        class="rotation-job-page__progress"
      />
    </header>

    <div class="rotation-job-page__stats">
      <BaseStatCard
        tone="green"
        :value="job.progress.done"
        :label="t('rotation.stats.done')"
      />
      <BaseStatCard
        tone="amber"
        :value="job.progress.manual_required"
        :label="t('rotation.stats.manual')"
      />
      <BaseStatCard
        tone="purple"
        :value="job.progress.cancelled"
        :label="t('rotation.stats.cancelled')"
      />
    </div>
    <p
      v-if="job.skipped_count"
      class="rotation-job-page__muted"
    >
      {{ t('rotation.detail.skipped', { count: job.skipped_count }) }}
    </p>

    <section class="rotation-job-page__section">
      <BaseEmptyState
        v-if="!job.tasks.length"
        :title="t('rotation.detail.noTasks')"
      />
      <RotationTaskTable
        v-else
        :tasks="job.tasks"
        :target-name="job.target_user?.full_name"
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

.rotation-job-page__header {
  display: flex;
  flex-direction: column;
  gap: var(--space-2);
  margin-bottom: var(--space-5);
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

.rotation-job-page__target {
  color: inherit;
  text-decoration: underline;
  text-decoration-thickness: 2px;
  text-underline-offset: 6px;
  text-decoration-color: var(--color-divider);
  transition: text-decoration-color var(--transition-fast);
}

.rotation-job-page__target:hover {
  text-decoration-color: currentcolor;
}

.rotation-job-page__progress {
  max-width: 640px;
  margin-top: var(--space-2);
}

.rotation-job-page__stats {
  display: flex;
  flex-wrap: wrap;
  gap: var(--space-3);
}

.rotation-job-page__section {
  margin-top: var(--space-6);
}

.rotation-job-page__muted {
  margin: 0;
  color: var(--color-text-muted);
}

.rotation-job-page__stats + .rotation-job-page__muted {
  margin-top: var(--space-3);
}
</style>
