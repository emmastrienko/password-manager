<script setup lang="ts">
import { Check, Copy, Eye, EyeOff, X } from '@lucide/vue'
import { ref } from 'vue'
import { useI18n } from 'vue-i18n'
import { RouterLink } from 'vue-router'

import type { RotationTask } from '@/api/types'
import BaseBadge from '@/components/BaseBadge.vue'
import BaseButton from '@/components/BaseButton.vue'
import BaseConfirmDialog from '@/components/BaseConfirmDialog.vue'
import BaseDialog from '@/components/BaseDialog.vue'
import BaseIconButton from '@/components/BaseIconButton.vue'
import BaseTextField from '@/components/BaseTextField.vue'
import { useErrorMessage } from '@/composables/useErrorMessage'
import { useToastStore } from '@/composables/useToastStore'
import { useRevealedSecret } from '@/features/credentials/useRevealedPassword'
import SourceLogo from '@/features/sources/SourceLogo.vue'
import { rotationApi } from '@/features/rotation/api'
import { TASK_TONE } from '@/features/rotation/presentation'
import { useCancelTask, useConfirmTask } from '@/features/rotation/queries'
import { formatDateTime } from '@/utils/format'

/**
 * One password change. While it is open, the admin shows the new password, sets it on
 * the site, then confirms (it becomes active) or cancels (the old one stays).
 */
const { task } = defineProps<{ task: RotationTask }>()

const { t } = useI18n()
const toast = useToastStore()
const errorMessage = useErrorMessage()

const secret = useRevealedSecret(() => rotationApi.revealPending(task.id))

async function guarded(action: () => Promise<unknown>, success?: string): Promise<boolean> {
  try {
    await action()
    if (success) toast.success(success)
    return true
  } catch (error) {
    toast.error(errorMessage(error))
    return false
  }
}

const confirmOpen = ref(false)
const confirmTask = useConfirmTask()

async function confirm(): Promise<void> {
  if (await guarded(() => confirmTask.mutateAsync(task.id), t('rotation.toast.confirmed'))) {
    confirmOpen.value = false
    secret.hide()
  }
}

const cancelOpen = ref(false)
const cancelNote = ref('')
const cancelTask = useCancelTask()

function openCancel(): void {
  cancelNote.value = ''
  cancelOpen.value = true
}

async function cancel(): Promise<void> {
  const note = cancelNote.value.trim() || null
  if (await guarded(() => cancelTask.mutateAsync({ taskId: task.id, note }), t('rotation.toast.cancelled'))) {
    cancelOpen.value = false
    secret.hide()
  }
}
</script>

<template>
  <tr class="rotation-task-row">
    <td>
      <RouterLink
        :to="{ name: 'source-detail', params: { sourceId: task.credential.source.id } }"
        class="rotation-task-row__source"
      >
        <SourceLogo :source="task.credential.source" />
        <span>
          <span class="rotation-task-row__name">{{ task.credential.source.name }}</span>
          <span class="rotation-task-row__login">{{ task.credential.login }}</span>
        </span>
      </RouterLink>
    </td>

    <td>
      <div class="rotation-task-row__badges">
        <BaseBadge :tone="TASK_TONE[task.status]">
          {{ t(`rotation.taskStatus.${task.status}`) }}
        </BaseBadge>
        <BaseBadge
          v-if="task.priority && task.status === 'manual_required'"
          tone="purple"
          :title="t('rotation.priorityHint')"
        >
          {{ t('rotation.priority') }}
        </BaseBadge>
      </div>
      <p
        v-if="task.note"
        class="rotation-task-row__note"
      >
        {{ task.note }}
      </p>
    </td>

    <td>
      <div
        v-if="task.status === 'manual_required'"
        class="rotation-task-row__password"
      >
        <code
          class="rotation-task-row__secret"
          :aria-label="secret.password.value === null ? t('rotation.columns.newPassword') : undefined"
        >{{ secret.password.value ?? '••••••••••' }}</code>
        <BaseIconButton
          :label="secret.password.value === null ? t('credentials.actions.show') : t('credentials.actions.hide')"
          :disabled="secret.pending.value"
          :aria-pressed="secret.password.value !== null"
          @click="guarded(secret.toggle)"
        >
          <component
            :is="secret.password.value === null ? EyeOff : Eye"
            :size="16"
            aria-hidden="true"
          />
        </BaseIconButton>
        <BaseIconButton
          :label="t('credentials.actions.copy')"
          :disabled="secret.pending.value"
          @click="guarded(secret.copy, t('common.copied'))"
        >
          <Copy
            :size="16"
            aria-hidden="true"
          />
        </BaseIconButton>
      </div>
      <span
        v-else
        class="rotation-task-row__muted"
      >
        {{
          task.completed_by
            ? t('rotation.completedBy', {
              name: task.completed_by.full_name,
              date: formatDateTime(task.completed_at),
            })
            : t('rotation.completedByProvider', { date: formatDateTime(task.completed_at) })
        }}
      </span>
    </td>

    <td>
      <div
        v-if="task.status === 'manual_required'"
        class="rotation-task-row__actions"
      >
        <BaseButton
          variant="secondary"
          @click="openCancel"
        >
          <X
            :size="16"
            aria-hidden="true"
          />
          {{ t('rotation.actions.cancel') }}
        </BaseButton>
        <BaseButton @click="confirmOpen = true">
          <Check
            :size="16"
            aria-hidden="true"
          />
          {{ t('rotation.actions.confirm') }}
        </BaseButton>
      </div>

      <BaseConfirmDialog
        v-model:open="confirmOpen"
        :title="t('rotation.confirm.title')"
        :text="t('rotation.confirm.text', { login: task.credential.login, source: task.credential.source.name })"
        :confirm-label="t('rotation.confirm.confirm')"
        :pending="confirmTask.isPending.value"
        @confirm="confirm"
      />
      <BaseDialog
        v-model:open="cancelOpen"
        :title="t('rotation.cancel.title')"
        :description="t('rotation.cancel.text', { login: task.credential.login })"
      >
        <BaseTextField
          v-model="cancelNote"
          :label="t('rotation.cancel.note')"
          :hint="t('rotation.cancel.noteHint')"
        />
        <template #footer>
          <BaseButton
            variant="secondary"
            @click="cancelOpen = false"
          >
            {{ t('common.cancel') }}
          </BaseButton>
          <BaseButton
            :disabled="cancelTask.isPending.value"
            @click="cancel"
          >
            {{ t('rotation.cancel.confirm') }}
          </BaseButton>
        </template>
      </BaseDialog>
    </td>
  </tr>
</template>

<style scoped>
.rotation-task-row td {
  height: var(--table-row-height);
  padding: var(--space-2) var(--space-4);
  border-top: 1px solid var(--color-divider);
  vertical-align: middle;
}

.rotation-task-row__source {
  display: inline-flex;
  align-items: center;
  gap: var(--space-3);
  color: var(--color-text);
  text-decoration: none;
}

.rotation-task-row__name {
  display: block;
  font-size: var(--text-small);
  color: var(--color-text-muted);
}

.rotation-task-row__login {
  display: block;
  font-weight: 600;
}

.rotation-task-row__badges,
.rotation-task-row__password,
.rotation-task-row__actions {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: var(--space-2);
}

.rotation-task-row__actions {
  justify-content: flex-end;
}

.rotation-task-row__secret {
  min-width: 12ch;
  font-family: var(--font-mono);
  font-size: var(--text-password);
  word-break: break-all;
}

.rotation-task-row__note {
  margin: var(--space-1) 0 0;
  font-size: var(--text-small);
  color: var(--color-text-muted);
}

.rotation-task-row__muted {
  font-size: var(--text-small);
  color: var(--color-text-muted);
}
</style>
