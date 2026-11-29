<script setup lang="ts">
import { computed, reactive, watch } from 'vue'
import { useI18n } from 'vue-i18n'

import { ApiError } from '@/api/http'
import type { Client } from '@/api/types'
import BaseButton from '@/components/BaseButton.vue'
import BaseDialog from '@/components/BaseDialog.vue'
import BaseTextField from '@/components/BaseTextField.vue'
import { useErrorMessage } from '@/composables/useErrorMessage'
import { useCreateClient, useUpdateClient } from '@/features/clients/queries'

/** Creates a client, or edits one when `client` is given. */
const { client } = defineProps<{ client?: Client }>()

const emit = defineEmits<{ saved: [client: Client] }>()

const open = defineModel<boolean>('open', { required: true })

const { t } = useI18n()
const errorMessage = useErrorMessage()

const form = reactive({ fullName: '', phone: '' })
const errors = reactive({ fullName: '', phone: '', form: '' })

watch(
  open,
  (isOpen) => {
    if (!isOpen) return
    form.fullName = client?.full_name ?? ''
    form.phone = client?.phone ?? ''
    Object.assign(errors, { fullName: '', phone: '', form: '' })
  },
  { immediate: true },
)

const createClient = useCreateClient()
const updateClient = useUpdateClient(() => client?.id ?? '')
const pending = computed(() => createClient.isPending.value || updateClient.isPending.value)

async function submit(): Promise<void> {
  errors.fullName = form.fullName.trim().length >= 2 ? '' : t('clients.form.nameRequired')
  errors.phone = ''
  errors.form = ''
  if (errors.fullName) return

  const data = { full_name: form.fullName.trim(), phone: form.phone.trim() || null }
  try {
    const saved = client ? await updateClient.mutateAsync(data) : await createClient.mutateAsync(data)
    emit('saved', saved)
    open.value = false
  } catch (error) {
    // Pydantic reports the phone pattern as a field error on `phone`.
    if (error instanceof ApiError && error.code === 'string_pattern_mismatch') {
      errors.phone = t('clients.form.phoneInvalid')
    } else {
      errors.form = errorMessage(error)
    }
  }
}
</script>

<template>
  <BaseDialog
    v-model:open="open"
    :title="client ? t('clients.edit.title') : t('clients.create.title')"
  >
    <form
      id="client-form"
      class="client-form"
      novalidate
      @submit.prevent="submit"
    >
      <BaseTextField
        v-model="form.fullName"
        :label="t('clients.form.name')"
        :hint="t('clients.form.nameHint')"
        :error="errors.fullName"
        autocomplete="off"
        required
      />
      <BaseTextField
        v-model="form.phone"
        type="tel"
        :label="t('clients.form.phone')"
        :error="errors.phone"
        autocomplete="off"
      />
      <p
        v-if="errors.form"
        class="client-form__error"
        role="alert"
      >
        {{ errors.form }}
      </p>
    </form>

    <template #footer>
      <BaseButton
        variant="secondary"
        @click="open = false"
      >
        {{ t('common.cancel') }}
      </BaseButton>
      <BaseButton
        type="submit"
        form="client-form"
        :disabled="pending"
      >
        {{ pending ? t('common.saving') : client ? t('common.save') : t('clients.create.submit') }}
      </BaseButton>
    </template>
  </BaseDialog>
</template>

<style scoped>
.client-form {
  display: flex;
  flex-direction: column;
  gap: var(--space-4);
}

.client-form__error {
  margin: 0;
  color: var(--color-danger);
}
</style>
