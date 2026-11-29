<script setup lang="ts">
import { Check, Copy, ExternalLink, Eye, EyeOff, Undo2 } from '@lucide/vue'
import { computed, ref } from 'vue'
import { useI18n } from 'vue-i18n'
import { RouterLink } from 'vue-router'

import type { RotationTask } from '@/api/types'
import BaseBadge, { type BadgeTone } from '@/components/BaseBadge.vue'
import BaseButton from '@/components/BaseButton.vue'
import BaseDialog from '@/components/BaseDialog.vue'
import BaseIconButton from '@/components/BaseIconButton.vue'
import BaseTextField from '@/components/BaseTextField.vue'
import RelativeTime from '@/components/RelativeTime.vue'
import { useErrorMessage } from '@/composables/useErrorMessage'
import { useNow } from '@/composables/useNow'
import { useToastStore } from '@/composables/useToastStore'
import { useRevealedSecret } from '@/features/credentials/useRevealedPassword'
import SourceLogo from '@/features/sources/SourceLogo.vue'
import { rotationApi } from '@/features/rotation/api'
import { useCancelTask, useConfirmTask } from '@/features/rotation/queries'
import { formatFullDateTime, formatRelative } from '@/utils/format'

/**
 * One password change, on one line. While it is open the admin opens the site, shows
 * or copies the new password, sets it there and confirms (with a few seconds to undo),
 * or skips it with a reason for the audit log; the old password then stays active.
 *
 * The confirm button follows that flow: outlined at first, then filled green (with one
 * pulse) once the admin copies the password or opens the site, so it asks for attention
 * only on the row being worked on.
 */
const { task, targetName } = defineProps<{
  task: RotationTask
  /** The person the job is about, named in the "viewed / copied" tooltip. */
  targetName?: string
}>()

const { t, tm, rt } = useI18n()
const toast = useToastStore()
const errorMessage = useErrorMessage()
const now = useNow()

const secret = useRevealedSecret(() => rotationApi.revealPending(task.id))
const isOpen = computed(() => task.status === 'manual_required')
const siteUrl = computed(() => task.credential.source.url ?? null)

/** The admin has started on this row: copied the new password or opened the site. */
const started = ref(false)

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

async function copyPassword(): Promise<void> {
  if (await guarded(secret.copy, t('common.copied'))) started.value = true
}

// ---- Status: only for closed rows; open rows are already "needs manual change" ----
const closedBadge = computed<{ tone: BadgeTone; label: string } | null>(() => {
  if (task.status === 'cancelled') return { tone: 'neutral', label: t('rotation.taskStatus.cancelled') }
  if (task.status === 'done') {
    return task.completed_by
      ? { tone: 'green', label: t('rotation.taskStatus.done') }
      : { tone: 'green', label: t('rotation.taskStatus.doneAuto') }
  }
  return null
})

const exposure = computed(() => {
  const seen = task.exposure
  if (!seen) return null
  const when = formatRelative(seen.at, now.value) ?? ''
  return {
    label: t(`rotation.exposure.${seen.purpose}`, { when }),
    hint: t('rotation.exposure.hint', {
      name: targetName ?? '',
      action: t(`rotation.exposure.${seen.purpose}Action`),
      date: formatFullDateTime(seen.at),
    }),
  }
})

// ---- Confirm: takes effect after a few seconds, so a misclick costs nothing ----
const CONFIRM_UNDO_MS = 5_000
const confirmTask = useConfirmTask()
const confirming = ref(false)
let confirmTimer: ReturnType<typeof setTimeout> | undefined
let confirmToast: number | undefined

function confirm(): void {
  confirming.value = true
  secret.hide()
  confirmTimer = setTimeout(() => void commitConfirm(), CONFIRM_UNDO_MS)
  confirmToast = toast.success(t('rotation.toast.confirmedPending', { login: task.credential.login }), {
    durationMs: CONFIRM_UNDO_MS,
    action: { label: t('rotation.actions.undo'), run: undoConfirm },
  })
}

function undoConfirm(): void {
  clearTimeout(confirmTimer)
  if (confirmToast !== undefined) toast.dismiss(confirmToast)
  confirming.value = false
  started.value = false
}

async function commitConfirm(): Promise<void> {
  // Runs even if the page was left meanwhile; only "Скасувати" stops it.
  if (!(await guarded(() => confirmTask.mutateAsync(task.id)))) confirming.value = false
}

// ---- Skip: the old password stays; the reason goes to the audit log ----
const skipOpen = ref(false)
const skipNote = ref('')
const cancelTask = useCancelTask()
const reasons = computed(() => (tm('rotation.cancel.reasons') as unknown[]).map((reason) => rt(reason as string)))
const canSkip = computed(() => skipNote.value.trim().length > 0 && !cancelTask.isPending.value)

function openSkip(): void {
  skipNote.value = ''
  skipOpen.value = true
}

async function skip(): Promise<void> {
  const note = skipNote.value.trim()
  if (!note) return
  if (await guarded(() => cancelTask.mutateAsync({ taskId: task.id, note }), t('rotation.toast.cancelled'))) {
    skipOpen.value = false
    secret.hide()
  }
}
</script>

<template>
  <tr
    :class="[
      'rotation-task-row',
      {
        'rotation-task-row--started': started && isOpen && !confirming,
        'rotation-task-row--confirming': confirming,
      },
    ]"
  >
    <td>
      <RouterLink
        :to="{ name: 'source-detail', params: { sourceId: task.credential.source.id } }"
        class="rotation-task-row__source"
      >
        <SourceLogo :source="task.credential.source" />
        <span class="rotation-task-row__names">
          <span class="rotation-task-row__login">{{ task.credential.login }}</span>
          <span class="rotation-task-row__name">{{ task.credential.source.name }}</span>
        </span>
      </RouterLink>
      <!-- Only on jobs about a person: what they did with the old password. -->
      <span
        v-if="exposure"
        class="rotation-task-row__seen rotation-task-row__seen--yes"
        :title="exposure.hint"
      >{{ exposure.label }}</span>
      <span
        v-else-if="targetName"
        class="rotation-task-row__seen"
      >{{ t('rotation.exposure.none') }}</span>
    </td>

    <td>
      <div
        v-if="isOpen && !confirming"
        class="rotation-task-row__line"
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
          @click="copyPassword"
        >
          <Copy
            :size="16"
            aria-hidden="true"
          />
        </BaseIconButton>
      </div>
      <span
        v-else-if="!isOpen && task.completed_at"
        class="rotation-task-row__muted"
      >
        <template v-if="task.completed_by">{{ task.completed_by.full_name }} · </template>
        <RelativeTime :value="task.completed_at" />
      </span>
    </td>

    <td>
      <div class="rotation-task-row__line rotation-task-row__actions">
        <!-- Closed rows: the outcome, and the reason when it was skipped. -->
        <template v-if="!isOpen">
          <span
            v-if="task.note"
            class="rotation-task-row__note"
            :title="task.note"
          >{{ task.note }}</span>
          <BaseBadge
            v-if="closedBadge"
            :tone="closedBadge.tone"
          >
            {{ closedBadge.label }}
          </BaseBadge>
        </template>
        <template v-else-if="confirming">
          <span
            class="rotation-task-row__done"
            role="status"
          >
            <Check
              :size="16"
              aria-hidden="true"
            />
            {{ t('rotation.confirming') }}
          </span>
          <BaseButton
            variant="ghost"
            size="small"
            @click="undoConfirm"
          >
            <Undo2
              :size="14"
              aria-hidden="true"
            />
            {{ t('rotation.actions.undo') }}
          </BaseButton>
        </template>
        <template v-else>
          <a
            v-if="siteUrl"
            :href="siteUrl"
            target="_blank"
            rel="noopener noreferrer"
            class="rotation-task-row__site"
            @click="started = true"
          >
            {{ t('rotation.actions.openSite') }}
            <ExternalLink
              :size="14"
              aria-hidden="true"
            />
          </a>
          <BaseButton
            variant="ghost"
            size="small"
            @click="openSkip"
          >
            {{ t('rotation.actions.cancel') }}
          </BaseButton>
          <BaseButton
            :variant="started ? 'success' : 'outline'"
            size="small"
            :class="['rotation-task-row__confirm', { 'rotation-task-row__confirm--ready': started }]"
            @click="confirm"
          >
            <Check
              :size="14"
              aria-hidden="true"
            />
            {{ t('rotation.actions.confirm') }}
          </BaseButton>
        </template>
      </div>

      <BaseDialog
        v-model:open="skipOpen"
        :title="t('rotation.cancel.title')"
        :description="t('rotation.cancel.text', { login: task.credential.login })"
      >
        <BaseTextField
          v-model="skipNote"
          :label="t('rotation.cancel.note')"
          :hint="t('rotation.cancel.noteHint')"
        />
        <div class="rotation-task-row__reasons">
          <button
            v-for="reason in reasons"
            :key="reason"
            type="button"
            :class="['rotation-task-row__reason', { 'rotation-task-row__reason--chosen': skipNote === reason }]"
            @click="skipNote = reason"
          >
            {{ reason }}
          </button>
        </div>
        <template #footer>
          <BaseButton
            variant="secondary"
            @click="skipOpen = false"
          >
            {{ t('common.cancel') }}
          </BaseButton>
          <BaseButton
            :disabled="!canSkip"
            @click="skip"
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
  height: 64px;
  padding: var(--space-2) var(--space-4);
  border-top: 1px solid var(--color-divider);
  vertical-align: middle;
  white-space: nowrap;
}

.rotation-task-row td {
  transition: background-color var(--transition-fast);
}

/* The row being worked on, so it is clear which one is in progress. */
.rotation-task-row--started td {
  background: var(--color-row-active);
}

.rotation-task-row--confirming td {
  background: var(--color-green-bg);
}

/* What the person did with the old password, under the login. */
.rotation-task-row__seen {
  display: block;
  margin-top: 2px;
  margin-left: calc(var(--avatar-size) + var(--space-3));
  font-size: var(--text-small);
  color: var(--color-text-muted);
}

.rotation-task-row__seen--yes {
  color: var(--color-purple-text);
  font-weight: 600;
}

.rotation-task-row__confirm {
  min-width: 168px;
  justify-content: center;
}

/* Once, when the button becomes the next step. */
.rotation-task-row__confirm--ready {
  animation: rotation-task-row-pulse 0.7s ease-out 1;
}

@keyframes rotation-task-row-pulse {
  0% {
    box-shadow: 0 0 0 0 rgb(21 128 61 / 45%);
  }

  100% {
    box-shadow: 0 0 0 10px rgb(21 128 61 / 0%);
  }
}

@media (prefers-reduced-motion: reduce) {
  .rotation-task-row__confirm--ready {
    animation: none;
  }
}

.rotation-task-row__done {
  display: inline-flex;
  align-items: center;
  gap: var(--space-1);
  color: var(--color-success);
  font-size: var(--text-small);
  font-weight: 600;
}

.rotation-task-row__source {
  display: inline-flex;
  align-items: center;
  gap: var(--space-3);
  color: var(--color-text);
  text-decoration: none;
}

.rotation-task-row__names {
  display: flex;
  flex-direction: column;
  line-height: 1.3;
}

.rotation-task-row__login {
  font-weight: 600;
}

.rotation-task-row__name {
  font-size: var(--text-small);
  color: var(--color-text-muted);
}

/* Badges, icons and buttons side by side: one line per row. */
.rotation-task-row__line {
  display: flex;
  flex-wrap: nowrap;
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
}

.rotation-task-row__note {
  max-width: 220px;
  overflow: hidden;
  font-size: var(--text-small);
  color: var(--color-text-muted);
  text-overflow: ellipsis;
}

.rotation-task-row__muted {
  font-size: var(--text-small);
  color: var(--color-text-muted);
}

.rotation-task-row__site {
  display: inline-flex;
  align-items: center;
  gap: var(--space-1);
  margin-right: var(--space-2);
  color: var(--color-blue-text);
  font-size: var(--text-small);
  font-weight: 600;
  text-decoration: none;
}

.rotation-task-row__site:hover {
  text-decoration: underline;
}

.rotation-task-row__reasons {
  display: flex;
  flex-wrap: wrap;
  gap: var(--space-2);
  margin-top: var(--space-3);
}

.rotation-task-row__reason {
  padding: var(--space-1) var(--space-3);
  border: 0;
  border-radius: var(--radius-pill);
  background: var(--color-panel);
  color: var(--color-text);
  font: inherit;
  font-size: var(--text-small);
  cursor: pointer;
}

.rotation-task-row__reason--chosen {
  background: var(--color-primary);
  color: var(--color-primary-text);
}
</style>
