<script setup lang="ts">
import { useI18n } from 'vue-i18n'

import type { RotationTask } from '@/api/types'
import RotationTaskRow from '@/features/rotation/RotationTaskRow.vue'

const { tasks, targetName } = defineProps<{
  tasks: RotationTask[]
  /** The person a job is about, for the "viewed / copied" hints. */
  targetName?: string
}>()

const { t } = useI18n()
</script>

<template>
  <div class="rotation-task-table">
    <table class="rotation-task-table__table">
      <thead>
        <tr>
          <th scope="col">
            {{ t('rotation.columns.credential') }}
          </th>
          <th scope="col">
            {{ t('rotation.columns.status') }}
          </th>
          <th scope="col">
            {{ t('rotation.columns.newPassword') }}
          </th>
          <th scope="col">
            <span class="visually-hidden">{{ t('rotation.columns.actions') }}</span>
          </th>
        </tr>
      </thead>
      <tbody>
        <RotationTaskRow
          v-for="task in tasks"
          :key="task.id"
          :task="task"
          :target-name="targetName"
        />
      </tbody>
    </table>
  </div>
</template>

<style scoped>
.rotation-task-table {
  overflow-x: auto;
  padding: var(--space-2);
  background: var(--color-card);
  border-radius: var(--radius-card);
}

.rotation-task-table__table {
  width: 100%;
  border-collapse: collapse;
}

.rotation-task-table__table th {
  padding: var(--space-3) var(--space-4);
  font-size: var(--text-small);
  font-weight: 500;
  color: var(--color-text-muted);
  text-align: left;
}
</style>
