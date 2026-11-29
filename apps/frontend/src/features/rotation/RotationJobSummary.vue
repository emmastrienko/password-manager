<script setup lang="ts">
import { computed } from 'vue'
import { useI18n } from 'vue-i18n'

import type { RotationJob } from '@/api/types'

/** "Звільнення: Іван Петренко" and a progress bar of finished changes. */
const { job } = defineProps<{ job: RotationJob }>()

const { t } = useI18n()

const target = computed(() => job.target_user?.full_name ?? job.target_source?.name ?? null)

const finished = computed(() => job.progress.done + job.progress.cancelled)
const percent = computed(() =>
  job.progress.total ? Math.round((finished.value / job.progress.total) * 100) : 100,
)
</script>

<template>
  <div class="rotation-job-summary">
    <span class="rotation-job-summary__title">
      {{ t(`rotation.trigger.${job.trigger}`) }}<template v-if="target">: {{ target }}</template>
    </span>
    <div
      class="rotation-job-summary__bar"
      role="progressbar"
      :aria-label="t('rotation.progress', { done: finished, total: job.progress.total })"
      :aria-valuenow="percent"
      aria-valuemin="0"
      aria-valuemax="100"
    >
      <span
        class="rotation-job-summary__fill"
        :style="{ width: `${percent}%` }"
      />
    </div>
    <span class="rotation-job-summary__count">
      {{ t('rotation.progress', { done: finished, total: job.progress.total }) }}
    </span>
  </div>
</template>

<style scoped>
.rotation-job-summary {
  display: grid;
  grid-template-columns: minmax(0, 1fr) minmax(120px, 200px) auto;
  align-items: center;
  gap: var(--space-4);
}

.rotation-job-summary__title {
  font-weight: 600;
}

.rotation-job-summary__bar {
  height: 8px;
  overflow: hidden;
  border-radius: var(--radius-pill);
  background: var(--color-panel);
}

.rotation-job-summary__fill {
  display: block;
  height: 100%;
  border-radius: inherit;
  background: var(--color-green-text);
  transition: width 0.3s ease;
}

.rotation-job-summary__count {
  font-size: var(--text-small);
  color: var(--color-text-muted);
  white-space: nowrap;
}
</style>
