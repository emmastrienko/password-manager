<script setup lang="ts">
import { Wand2 } from '@lucide/vue'
import { computed, defineAsyncComponent, reactive, ref, watch } from 'vue'
import { useI18n } from 'vue-i18n'

import { ApiError } from '@/api/http'
import BaseButton from '@/components/BaseButton.vue'
import BaseComboboxSelect from '@/components/BaseComboboxSelect.vue'
import BaseDialog from '@/components/BaseDialog.vue'
import BaseIconButton from '@/components/BaseIconButton.vue'
import BaseTextField from '@/components/BaseTextField.vue'
import { useErrorMessage } from '@/composables/useErrorMessage'
import { useClientOptions } from '@/features/clients/queries'
import { useCreateCredential } from '@/features/credentials/queries'
import { sourcesApi } from '@/features/sources/api'
import { useSourceOptions } from '@/features/sources/queries'

// The editor (ProseMirror) is heavy; load it only when a dialog actually opens.
const BaseRichTextEditor = defineAsyncComponent(() => import('@/components/BaseRichTextEditor.vue'))

/**
 * Adds an account; the password is pre-filled by the source's policy. Opened from a
 * source, the source is fixed; opened from a client (ТЗ 5.4), the client is preset and
 * the source is picked here.
 */
const { sourceId, clientId } = defineProps<{ sourceId?: string; clientId?: string }>()

const emit = defineEmits<{ created: [] }>()

const open = defineModel<boolean>('open', { required: true })

const { t } = useI18n()
const errorMessage = useErrorMessage()

const form = reactive({ login: '', password: '', comment: '', clientId: '', sourceId: '' })
const errors = reactive({ login: '', password: '', source: '', form: '' })
const generating = ref(false)
const chosenSource = computed(() => sourceId ?? form.sourceId)

const sourceOptions = useSourceOptions(() => open.value && !sourceId)

async function generate(): Promise<void> {
  if (!chosenSource.value) return
  generating.value = true
  try {
    form.password = (await sourcesApi.generatePassword(chosenSource.value)).password
  } catch (error) {
    errors.form = errorMessage(error)
  } finally {
    generating.value = false
  }
}

// Immediate: a dialog created already open (e.g. from a list row) is set up as well.
watch(
  open,
  (isOpen) => {
    if (!isOpen) {
      form.password = '' // do not keep a secret around after the dialog closes
      return
    }
    Object.assign(form, { login: '', password: '', comment: '', clientId: clientId ?? '', sourceId: '' })
    Object.assign(errors, { login: '', password: '', source: '', form: '' })
    void generate()
  },
  { immediate: true },
)

// A source picked here brings its own password rules: generate for it.
watch(
  () => form.sourceId,
  (picked) => {
    if (picked) {
      errors.source = ''
      void generate()
    }
  },
)

const clientOptions = useClientOptions(open)
const clientSelectOptions = computed(() => [
  { value: '', label: t('credentials.noClient') },
  ...clientOptions.value,
])

const createCredential = useCreateCredential(chosenSource)
const pending = computed(() => createCredential.isPending.value)

async function submit(): Promise<void> {
  errors.login = form.login.trim() ? '' : t('credentials.form.loginRequired')
  errors.password = form.password ? '' : t('credentials.form.passwordRequired')
  errors.source = chosenSource.value ? '' : t('credentials.form.sourceRequired')
  errors.form = ''
  if (errors.login || errors.password || errors.source) return
  try {
    await createCredential.mutateAsync({
      login: form.login.trim(),
      password: form.password,
      comment: form.comment || null,
      client_id: form.clientId || null,
    })
    emit('created')
    open.value = false
  } catch (error) {
    if (error instanceof ApiError && error.code === 'credential_login_taken') {
      errors.login = errorMessage(error)
    } else {
      errors.form = errorMessage(error)
    }
  }
}
</script>

<template>
  <BaseDialog
    v-model:open="open"
    wide
    :title="t('credentials.create.title')"
  >
    <form
      id="credential-form"
      class="credential-form"
      novalidate
      @submit.prevent="submit"
    >
      <div
        v-if="!sourceId"
        class="credential-form__client"
      >
        <span class="credential-form__label">{{ t('credentials.form.source') }}</span>
        <BaseComboboxSelect
          v-model="form.sourceId"
          :options="sourceOptions"
          :label="t('credentials.form.source')"
          :placeholder="t('credentials.form.sourcePlaceholder')"
        />
        <span
          v-if="errors.source"
          class="credential-form__error"
          role="alert"
        >{{ errors.source }}</span>
      </div>
      <BaseTextField
        v-model="form.login"
        :label="t('credentials.form.login')"
        :error="errors.login"
        autocomplete="off"
        required
      />
      <div class="credential-form__password">
        <BaseTextField
          v-model="form.password"
          type="password"
          :label="t('credentials.form.password')"
          :error="errors.password"
          autocomplete="new-password"
          monospace
          required
        />
        <BaseIconButton
          class="credential-form__generate"
          :label="t('credentials.actions.generate')"
          :disabled="generating"
          @click="generate"
        >
          <Wand2
            :size="16"
            aria-hidden="true"
          />
        </BaseIconButton>
      </div>
      <div class="credential-form__client">
        <span class="credential-form__label">{{ t('credentials.form.client') }}</span>
        <BaseComboboxSelect
          v-model="form.clientId"
          :options="clientSelectOptions"
          :label="t('credentials.form.client')"
        />
        <span class="credential-form__hint">{{ t('credentials.form.clientHint') }}</span>
      </div>
      <BaseRichTextEditor
        v-model="form.comment"
        :label="t('credentials.form.comment')"
        :hint="t('credentials.form.commentHint')"
      />
      <p
        v-if="errors.form"
        class="credential-form__error"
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
        form="credential-form"
        :disabled="pending"
      >
        {{ pending ? t('common.saving') : t('credentials.create.submit') }}
      </BaseButton>
    </template>
  </BaseDialog>
</template>

<style scoped>
.credential-form__error {
  font-size: var(--text-small);
  color: var(--color-danger);
}

.credential-form {
  display: flex;
  flex-direction: column;
  gap: var(--space-4);
}

.credential-form__password {
  display: flex;
  align-items: flex-start;
  gap: var(--space-2);
}

.credential-form__password > :first-child {
  flex: 1;
}

.credential-form__generate {
  /* aligned with the input, below the label */
  margin-top: calc(var(--text-secondary) * 1.45 + var(--space-1) + (var(--control-height) - var(--icon-button-size)) / 2);
}

.credential-form__client {
  display: flex;
  flex-direction: column;
  gap: var(--space-1);
}

.credential-form__label {
  font-size: var(--text-secondary);
  color: var(--color-text-muted);
}

.credential-form__hint {
  padding: 0 var(--space-4);
  font-size: var(--text-small);
  color: var(--color-text-muted);
}

.credential-form__error {
  margin: 0;
  color: var(--color-danger);
}
</style>
