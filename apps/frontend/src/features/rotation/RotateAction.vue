<script setup lang="ts">
import { RefreshCw } from '@lucide/vue'
import { computed } from 'vue'
import { useI18n } from 'vue-i18n'
import { useRouter } from 'vue-router'

import type { RotationJobDetail } from '@/api/types'
import BaseButton from '@/components/BaseButton.vue'
import BaseConfirmDialog from '@/components/BaseConfirmDialog.vue'
import BaseIconButton from '@/components/BaseIconButton.vue'
import { useErrorMessage } from '@/composables/useErrorMessage'
import { useToastStore } from '@/composables/useToastStore'
import { useRotateCredential, useRotateSource, useRotateUser } from '@/features/rotation/queries'

/**
 * "Змінити пароль(і)": US-24 (one password), US-27 (a source), US-23 (a user's passwords).
 * New passwords are stored as pending, so nobody loses access while they are changed
 * on the sites; bulk changes open the job page to work through them.
 */
const {
  kind,
  id,
  name,
  icon = false,
  bare = false,
  count,
} = defineProps<{
  kind: 'credential' | 'source' | 'user'
  id: string
  name: string
  /** A compact icon button instead of a labelled one. */
  icon?: boolean
  /** No button at all: the parent opens the dialog through `v-model:open` (e.g. from a menu). */
  bare?: boolean
  /** How many passwords will change, spelled out in the confirmation when known. */
  count?: number
}>()

const { t } = useI18n()
const router = useRouter()
const toast = useToastStore()
const errorMessage = useErrorMessage()

const mutations = {
  credential: useRotateCredential(),
  source: useRotateSource(),
  user: useRotateUser(),
}
const mutation = computed(() => mutations[kind])

const open = defineModel<boolean>('open', { default: false })

const text = computed(() => {
  const what = t(`rotation.start.${kind}.text`, { name })
  return count === undefined ? what : `${t('rotation.start.tasks', { n: count }, count)} ${what}`
})

async function confirm(): Promise<void> {
  let job: RotationJobDetail
  try {
    job = await mutation.value.mutateAsync(id)
  } catch (error) {
    toast.error(errorMessage(error))
    return
  }
  open.value = false
  if (kind === 'credential') {
    toast.success(t('rotation.toast.startedOne'))
  } else {
    toast.success(t('rotation.toast.started', { count: job.progress.total }))
    void router.push({ name: 'rotation-job', params: { jobId: job.id } })
  }
}
</script>

<template>
  <template v-if="bare" />
  <BaseIconButton
    v-else-if="icon"
    :label="t(`rotation.start.${kind}.button`)"
    @click="open = true"
  >
    <RefreshCw
      :size="16"
      aria-hidden="true"
    />
  </BaseIconButton>
  <BaseButton
    v-else
    variant="secondary"
    @click="open = true"
  >
    <RefreshCw
      :size="16"
      aria-hidden="true"
    />
    {{ t(`rotation.start.${kind}.button`) }}
  </BaseButton>

  <BaseConfirmDialog
    v-model:open="open"
    :title="t(`rotation.start.${kind}.title`)"
    :text="text"
    :confirm-label="t('rotation.start.confirm')"
    :pending="mutation.isPending.value"
    @confirm="confirm"
  />
</template>
