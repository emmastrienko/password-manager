<script setup lang="ts">
import { computed, reactive, ref, watch } from 'vue'
import { useI18n } from 'vue-i18n'

import { ApiError } from '@/api/http'
import type { PasswordPolicy, Source } from '@/api/types'
import BaseButton from '@/components/BaseButton.vue'
import BaseCheckbox from '@/components/BaseCheckbox.vue'
import BaseDialog from '@/components/BaseDialog.vue'
import BaseTextField from '@/components/BaseTextField.vue'
import { useErrorMessage } from '@/composables/useErrorMessage'
import { DEFAULT_POLICY } from '@/features/sources/policy'
import { useCreateSource, useUpdateSource } from '@/features/sources/queries'

/** Creates a source, or edits one when `source` is given. */
const { source } = defineProps<{ source?: Source }>()

const emit = defineEmits<{ saved: [source: Source] }>()

const open = defineModel<boolean>('open', { required: true })

const { t } = useI18n()
const errorMessage = useErrorMessage()

const form = reactive({ name: '', url: '', customPolicy: false })
const policy = reactive<PasswordPolicy>({ ...DEFAULT_POLICY })
const length = computed({
  get: () => String(policy.length),
  set: (value: string) => {
    policy.length = Number.parseInt(value, 10) || DEFAULT_POLICY.length
  },
})
const errors = reactive({ name: '', url: '', form: '' })

watch(
  open,
  (isOpen) => {
    if (!isOpen) return
    form.name = source?.name ?? ''
    form.url = source?.url ?? ''
    form.customPolicy = Boolean(source?.password_policy)
    Object.assign(policy, DEFAULT_POLICY, source?.password_policy ?? {})
    Object.assign(errors, { name: '', url: '', form: '' })
  },
  { immediate: true },
)

const classes = ['lowercase', 'uppercase', 'digits', 'symbols'] as const
const enabledClasses = computed(() => classes.filter((key) => policy[key]).length)

const createSource = useCreateSource()
const updateSource = useUpdateSource(() => source?.id ?? '')
const pending = computed(() => createSource.isPending.value || updateSource.isPending.value)

const submitted = ref(false)

async function submit(): Promise<void> {
  submitted.value = true
  errors.name = form.name.trim() ? '' : t('sources.form.nameRequired')
  errors.url = ''
  errors.form = ''
  if (errors.name) return

  const data = {
    name: form.name.trim(),
    url: form.url.trim() || null,
    password_policy: form.customPolicy ? { ...policy } : null,
  }
  try {
    const saved = source
      ? await updateSource.mutateAsync(data)
      : await createSource.mutateAsync(data)
    emit('saved', saved)
    open.value = false
  } catch (error) {
    const message = errorMessage(error)
    if (error instanceof ApiError && error.code === 'source_name_taken') errors.name = message
    else if (error instanceof ApiError && error.code.startsWith('url_')) errors.url = message
    else errors.form = message
  }
}
</script>

<template>
  <BaseDialog
    v-model:open="open"
    :title="source ? t('sources.edit.title') : t('sources.create.title')"
  >
    <form
      id="source-form"
      class="source-form"
      novalidate
      @submit.prevent="submit"
    >
      <BaseTextField
        v-model="form.name"
        :label="t('sources.form.name')"
        :error="errors.name"
        autocomplete="off"
        required
      />
      <BaseTextField
        v-model="form.url"
        type="url"
        :label="t('sources.form.url')"
        :hint="t('sources.form.urlHint')"
        :error="errors.url"
        autocomplete="off"
      />

      <fieldset class="source-form__policy">
        <legend class="visually-hidden">
          {{ t('sources.detail.policy') }}
        </legend>
        <BaseCheckbox
          v-model="form.customPolicy"
          :label="t('sources.form.customPolicy')"
        />
        <p class="source-form__hint">
          {{ t('sources.form.customPolicyHint') }}
        </p>
        <div
          v-if="form.customPolicy"
          class="source-form__policy-fields"
        >
          <BaseTextField
            v-model="length"
            type="number"
            :min="8"
            :max="128"
            :label="t('sources.form.length')"
          />
          <BaseCheckbox
            v-for="key in classes"
            :key="key"
            v-model="policy[key]"
            :label="t(`sources.form.${key}`)"
            :disabled="policy[key] && enabledClasses === 1"
          />
          <BaseCheckbox
            v-model="policy.exclude_ambiguous"
            :label="t('sources.form.excludeAmbiguous')"
          />
        </div>
      </fieldset>

      <p
        v-if="errors.form"
        class="source-form__error"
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
        form="source-form"
        :disabled="pending"
      >
        {{ pending ? t('common.saving') : source ? t('common.save') : t('sources.create.submit') }}
      </BaseButton>
    </template>
  </BaseDialog>
</template>

<style scoped>
.source-form {
  display: flex;
  flex-direction: column;
  gap: var(--space-4);
}

.source-form__policy {
  display: flex;
  flex-direction: column;
  gap: var(--space-2);
  margin: 0;
  padding: 0;
  border: 0;
}

.source-form__policy-fields {
  display: flex;
  flex-direction: column;
  gap: var(--space-3);
  padding: var(--space-4);
  border-radius: var(--radius-icon-button);
  background: var(--color-panel);
}

.source-form__hint {
  margin: 0;
  font-size: var(--text-small);
  color: var(--color-text-muted);
}

.source-form__error {
  margin: 0;
  color: var(--color-danger);
}
</style>
