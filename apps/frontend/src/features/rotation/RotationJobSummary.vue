<script setup lang="ts">
import { computed } from 'vue'
import { useI18n } from 'vue-i18n'

import type { RotationJob } from '@/api/types'
import RotationProgress from '@/features/rotation/RotationProgress.vue'

/** One line in the list of jobs: "Звільнення: Іван Петренко" and its progress. */
const { job } = defineProps<{ job: RotationJob }>()

const { t } = useI18n()

const target = computed(() => job.target_user?.full_name ?? job.target_source?.name ?? null)
</script>

<template>
  <div class="rotation-job-summary">
    <span class="rotation-job-summary__title">
      {{ t(`rotation.trigger.${job.trigger}`) }}<template v-if="target">: {{ target }}</template>
    </span>
    <RotationProgress :job="job" />
  </div>
</template>

<style scoped>
.rotation-job-summary {
  display: grid;
  grid-template-columns: minmax(0, 1fr) minmax(200px, 320px);
  align-items: center;
  gap: var(--space-4);
}

.rotation-job-summary__title {
  font-weight: 600;
}
</style>
