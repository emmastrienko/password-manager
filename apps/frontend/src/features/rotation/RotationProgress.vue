<script setup lang="ts">
import { computed } from 'vue'
import { useI18n } from 'vue-i18n'

import type { RotationJob } from '@/api/types'

/** How many changes of a job are finished (changed or skipped): a bar and "1 з 4 завершено". */
const { job } = defineProps<{ job: RotationJob }>()

const { t } = useI18n()

const finished = computed(() => job.progress.done + job.progress.cancelled)
const percent = computed(() =>
  job.progress.total ? Math.round((finished.value / job.progress.total) * 100) : 100,
)
const label = computed(() => t('rotation.progress', { done: finished.value, total: job.progress.total }))
</script>

<template>
  <div class="rotation-progress">
    <div
      class="rotation-progress__bar"
      role="progressbar"
      :aria-label="label"
      :aria-valuenow="percent"
      aria-valuemin="0"
      aria-valuemax="100"
    >
      <span
        class="rotation-progress__fill"
        :style="{ width: `${percent}%` }"
      />
    </div>
    <span class="rotation-progress__label">{{ label }}</span>
  </div>
</template>

<style scoped>
.rotation-progress {
  display: flex;
  align-items: center;
  gap: var(--space-3);
  min-width: 0;
}

.rotation-progress__bar {
  flex: 1;
  height: 8px;
  overflow: hidden;
  border-radius: var(--radius-pill);
  /* A translucent track, visible on both white cards and the grey page. */
  background: rgb(14 14 16 / 8%);
}

.rotation-progress__fill {
  display: block;
  height: 100%;
  border-radius: inherit;
  background: var(--color-green-text);
  transition: width 0.3s ease;
}

.rotation-progress__label {
  font-size: var(--text-small);
  color: var(--color-text-muted);
  white-space: nowrap;
}

@media (prefers-reduced-motion: reduce) {
  .rotation-progress__fill {
    transition: none;
  }
}
</style>
