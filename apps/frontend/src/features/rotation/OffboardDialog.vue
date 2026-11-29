<script setup lang="ts">
import { computed, ref, watch } from 'vue'
import { useI18n } from 'vue-i18n'
import { useRouter } from 'vue-router'

import type { User } from '@/api/types'
import BaseBadge from '@/components/BaseBadge.vue'
import BaseButton from '@/components/BaseButton.vue'
import BaseDialog from '@/components/BaseDialog.vue'
import BaseTextField from '@/components/BaseTextField.vue'
import { useErrorMessage } from '@/composables/useErrorMessage'
import { useToastStore } from '@/composables/useToastStore'
import { useOffboard, useOffboardPreview } from '@/features/rotation/queries'

/**
 * US-20: one click ends the person's access and starts changing every password they
 * could see. The dialog lists those passwords (the ones they opened first) and asks
 * for the full name, as offboarding cannot be undone.
 */
const { user } = defineProps<{ user: User }>()

const open = defineModel<boolean>('open', { required: true })

const { t } = useI18n()
const router = useRouter()
const toast = useToastStore()
const errorMessage = useErrorMessage()

const preview = useOffboardPreview(() => user.id, open)
const credentials = computed(() => preview.data.value?.credentials ?? [])
const revealedCount = computed(() => credentials.value.filter((item) => item.revealed).length)

const typed = ref('')
watch(open, () => {
  typed.value = ''
})
const offboard = useOffboard()
const canConfirm = computed(
  () =>
    !offboard.isPending.value &&
    !preview.isPending.value &&
    typed.value.trim() === user.full_name.trim(),
)

async function confirm(): Promise<void> {
  try {
    const job = await offboard.mutateAsync(user.id)
    toast.success(t('offboard.toast.done', { count: job.progress.total }))
    open.value = false
    void router.push({ name: 'rotation-job', params: { jobId: job.id } })
  } catch (error) {
    toast.error(errorMessage(error))
  }
}
</script>

<template>
  <BaseDialog
    v-model:open="open"
    wide
    :title="t('offboard.title', { name: user.full_name })"
    :description="t('offboard.description')"
  >
    <ul class="offboard-dialog__steps">
      <li>{{ t('offboard.steps.block') }}</li>
      <li>{{ t('offboard.steps.sessions') }}</li>
      <li>{{ t('offboard.steps.access') }}</li>
      <li>{{ t('offboard.steps.rotate', { count: credentials.length }) }}</li>
    </ul>

    <p
      v-if="preview.isPending.value"
      class="offboard-dialog__muted"
    >
      {{ t('common.loading') }}
    </p>
    <p
      v-else-if="preview.isError.value"
      class="offboard-dialog__muted"
    >
      {{ errorMessage(preview.error.value) }}
    </p>
    <p
      v-else-if="!credentials.length"
      class="offboard-dialog__muted"
    >
      {{ t('offboard.noCredentials') }}
    </p>
    <template v-else>
      <p
        v-if="revealedCount"
        class="offboard-dialog__muted"
      >
        {{ t('offboard.revealedNote', { count: revealedCount }) }}
      </p>
      <ul class="offboard-dialog__list">
        <li
          v-for="item in credentials"
          :key="item.credential.id"
          class="offboard-dialog__item"
        >
          <span>
            <span class="offboard-dialog__source">{{ item.credential.source.name }}</span>
            {{ item.credential.login }}
          </span>
          <BaseBadge
            v-if="item.revealed"
            tone="purple"
          >
            {{ t('rotation.priority') }}
          </BaseBadge>
        </li>
      </ul>
    </template>

    <BaseTextField
      v-model="typed"
      :label="t('offboard.typeName')"
      autocomplete="off"
    />

    <template #footer>
      <BaseButton
        variant="secondary"
        @click="open = false"
      >
        {{ t('common.cancel') }}
      </BaseButton>
      <BaseButton
        variant="danger"
        :disabled="!canConfirm"
        @click="confirm"
      >
        {{ t('offboard.confirm') }}
      </BaseButton>
    </template>
  </BaseDialog>
</template>

<style scoped>
.offboard-dialog__steps {
  margin: 0 0 var(--space-4);
  padding-left: var(--space-5);
  line-height: 1.6;
}

.offboard-dialog__list {
  display: flex;
  flex-direction: column;
  max-height: 240px;
  margin: 0 0 var(--space-4);
  padding: var(--space-1) var(--space-3);
  overflow-y: auto;
  border-radius: var(--radius-card);
  background: var(--color-panel);
  list-style: none;
}

.offboard-dialog__item {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: var(--space-3);
  padding: var(--space-2) 0;
}

.offboard-dialog__item + .offboard-dialog__item {
  border-top: 1px solid var(--color-divider);
}

.offboard-dialog__source {
  margin-right: var(--space-2);
  color: var(--color-text-muted);
}

.offboard-dialog__muted {
  margin: 0 0 var(--space-3);
  color: var(--color-text-muted);
}
</style>
