<script setup lang="ts">
import { Copy } from '@lucide/vue'
import { useI18n } from 'vue-i18n'

import BaseButton from '@/components/BaseButton.vue'
import BaseDialog from '@/components/BaseDialog.vue'
import BaseIconButton from '@/components/BaseIconButton.vue'
import { useClipboard } from '@/composables/useClipboard'
import { useErrorMessage } from '@/composables/useErrorMessage'
import { useToastStore } from '@/composables/useToastStore'

/** Shows a freshly issued temporary password exactly once. */
const { password } = defineProps<{ password: string }>()

const open = defineModel<boolean>('open', { required: true })

const { t } = useI18n()
const toast = useToastStore()
const errorMessage = useErrorMessage()
const { copySecret } = useClipboard()

async function copy(): Promise<void> {
  try {
    await copySecret(password)
    toast.success(t('common.copied'))
  } catch (error) {
    toast.error(errorMessage(error))
  }
}
</script>

<template>
  <BaseDialog
    v-model:open="open"
    :title="t('users.temporaryPassword.title')"
    :description="t('users.temporaryPassword.text')"
  >
    <div class="temporary-password">
      <code class="temporary-password__value">{{ password }}</code>
      <BaseIconButton
        :label="t('common.copy')"
        @click="copy"
      >
        <Copy
          :size="16"
          aria-hidden="true"
        />
      </BaseIconButton>
    </div>

    <template #footer>
      <BaseButton @click="open = false">
        {{ t('common.done') }}
      </BaseButton>
    </template>
  </BaseDialog>
</template>

<style scoped>
.temporary-password {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: var(--space-3);
  padding: var(--space-3) var(--space-3) var(--space-3) var(--space-4);
  border-radius: var(--radius-pill);
  background: var(--color-panel);
}

.temporary-password__value {
  font-family: var(--font-mono);
  font-size: var(--text-password);
  letter-spacing: 0.04em;
  word-break: break-all;
}
</style>
