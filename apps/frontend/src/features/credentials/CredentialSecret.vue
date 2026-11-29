<script setup lang="ts">
import { Copy, Eye, EyeOff } from '@lucide/vue'
import { useI18n } from 'vue-i18n'

import BaseIconButton from '@/components/BaseIconButton.vue'
import { useErrorMessage } from '@/composables/useErrorMessage'
import { useToastStore } from '@/composables/useToastStore'
import { useRevealedPassword } from '@/features/credentials/useRevealedPassword'

/** A masked password with show and copy; each reveal is audited on the server. */
const { credentialId } = defineProps<{ credentialId: string }>()

const { t } = useI18n()
const toast = useToastStore()
const errorMessage = useErrorMessage()
const revealed = useRevealedPassword(() => credentialId)

async function guarded(action: () => Promise<unknown>, success?: string): Promise<void> {
  try {
    await action()
    if (success) toast.success(success)
  } catch (error) {
    toast.error(errorMessage(error))
  }
}
</script>

<template>
  <span class="credential-secret">
    <code
      class="credential-secret__value"
      :aria-label="revealed.password.value === null ? t('credentials.columns.password') : undefined"
    >{{ revealed.password.value ?? '••••••••••' }}</code>
    <BaseIconButton
      :label="revealed.password.value === null ? t('credentials.actions.show') : t('credentials.actions.hide')"
      :disabled="revealed.pending.value"
      :aria-pressed="revealed.password.value !== null"
      @click="guarded(revealed.toggle)"
    >
      <component
        :is="revealed.password.value === null ? EyeOff : Eye"
        :size="16"
        aria-hidden="true"
      />
    </BaseIconButton>
    <BaseIconButton
      :label="t('credentials.actions.copy')"
      :disabled="revealed.pending.value"
      @click="guarded(revealed.copy, t('common.copied'))"
    >
      <Copy
        :size="16"
        aria-hidden="true"
      />
    </BaseIconButton>
  </span>
</template>

<style scoped>
.credential-secret {
  display: inline-flex;
  align-items: center;
  gap: var(--space-1);
}

.credential-secret__value {
  min-width: 12ch;
  font-family: var(--font-mono);
  font-size: var(--text-password);
  word-break: break-all;
}
</style>
