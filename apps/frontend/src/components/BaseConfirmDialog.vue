<script setup lang="ts">
import { computed, ref, watch } from 'vue'
import { useI18n } from 'vue-i18n'

import BaseButton from '@/components/BaseButton.vue'
import BaseDialog from '@/components/BaseDialog.vue'
import BaseTextField from '@/components/BaseTextField.vue'

/**
 * Confirmation for consequential actions. With `confirmText`, the person must type
 * that exact text (e.g. a full name) before the button unlocks.
 */
const {
  title,
  text,
  confirmLabel,
  danger = false,
  pending = false,
  confirmText,
  confirmTextLabel,
} = defineProps<{
  title: string
  text: string
  confirmLabel: string
  danger?: boolean
  pending?: boolean
  confirmText?: string
  confirmTextLabel?: string
}>()

const emit = defineEmits<{ confirm: [] }>()

const open = defineModel<boolean>('open', { required: true })

const { t } = useI18n()

const typed = ref('')
watch(open, () => {
  typed.value = ''
})

const canConfirm = computed(
  () => !pending && (!confirmText || typed.value.trim() === confirmText.trim()),
)
</script>

<template>
  <BaseDialog
    v-model:open="open"
    :title="title"
    :description="text"
  >
    <BaseTextField
      v-if="confirmText"
      v-model="typed"
      :label="confirmTextLabel ?? confirmText"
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
        :variant="danger ? 'danger' : 'primary'"
        :disabled="!canConfirm"
        @click="emit('confirm')"
      >
        {{ confirmLabel }}
      </BaseButton>
    </template>
  </BaseDialog>
</template>
