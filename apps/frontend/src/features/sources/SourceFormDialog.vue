<script setup lang="ts">
import { ImagePlus, X } from '@lucide/vue'
import { computed, onBeforeUnmount, reactive, ref, watch } from 'vue'
import { useI18n } from 'vue-i18n'

import { ApiError } from '@/api/http'
import type { PasswordPolicy, Source } from '@/api/types'
import BaseButton from '@/components/BaseButton.vue'
import BaseCheckbox from '@/components/BaseCheckbox.vue'
import BaseDialog from '@/components/BaseDialog.vue'
import BaseIconButton from '@/components/BaseIconButton.vue'
import BaseTextField from '@/components/BaseTextField.vue'
import { useErrorMessage } from '@/composables/useErrorMessage'
import { useToastStore } from '@/composables/useToastStore'
import { sourcesApi } from '@/features/sources/api'
import { DEFAULT_POLICY } from '@/features/sources/policy'
import { useCreateSource, useSourceCache, useUpdateSource } from '@/features/sources/queries'

/**
 * Creates a source (ТЗ 2: logo and name, plus the address and password rules), or edits
 * one when `source` is given; an existing source changes its logo on its own page.
 */
const { source } = defineProps<{ source?: Source }>()

const emit = defineEmits<{ saved: [source: Source] }>()

const open = defineModel<boolean>('open', { required: true })

const { t } = useI18n()
const errorMessage = useErrorMessage()
const toast = useToastStore()
const cache = useSourceCache()

// ---- Logo (new sources only): previewed here, uploaded right after the source exists ----
const logo = ref<File | null>(null)
const logoPreview = ref<string | null>(null)

function setLogo(file: File | null): void {
  if (logoPreview.value) URL.revokeObjectURL(logoPreview.value)
  logo.value = file
  logoPreview.value = file ? URL.createObjectURL(file) : null
}

function onLogoPicked(event: Event): void {
  const input = event.target as HTMLInputElement
  setLogo(input.files?.[0] ?? null)
  input.value = ''
}

onBeforeUnmount(() => setLogo(null))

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
    setLogo(null)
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
    let saved = source
      ? await updateSource.mutateAsync(data)
      : await createSource.mutateAsync(data)
    if (!source && logo.value) {
      // The source is saved either way; a rejected file only loses the logo.
      try {
        saved = await sourcesApi.uploadLogo(saved.id, logo.value)
        cache.store(saved)
      } catch (error) {
        toast.error(t('sources.create.logoFailed', { reason: errorMessage(error) }))
      }
    }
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
      <div
        v-if="!source"
        class="source-form__logo"
      >
        <label class="source-form__logo-pick">
          <img
            v-if="logoPreview"
            :src="logoPreview"
            alt=""
            class="source-form__logo-image"
          >
          <ImagePlus
            v-else
            :size="22"
            aria-hidden="true"
          />
          <input
            type="file"
            accept="image/png,image/jpeg,image/webp"
            class="visually-hidden"
            @change="onLogoPicked"
          >
          <span class="visually-hidden">{{ t('sources.form.logo') }}</span>
        </label>
        <span class="source-form__logo-text">
          <span class="source-form__logo-title">{{ t('sources.form.logo') }}</span>
          <span class="source-form__hint">{{ logo ? logo.name : t('sources.form.logoHint') }}</span>
        </span>
        <BaseIconButton
          v-if="logo"
          :label="t('sources.logo.remove')"
          @click="setLogo(null)"
        >
          <X
            :size="16"
            aria-hidden="true"
          />
        </BaseIconButton>
      </div>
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
.source-form__logo {
  display: flex;
  align-items: center;
  gap: var(--space-3);
}

/* The picker is the logo tile itself: a dashed square, then the chosen image. */
.source-form__logo-pick {
  display: grid;
  flex-shrink: 0;
  place-items: center;
  width: 56px;
  height: 56px;
  overflow: hidden;
  border: 1.5px dashed var(--color-divider);
  border-radius: var(--radius-card);
  background: var(--color-panel);
  color: var(--color-text-muted);
  cursor: pointer;
  transition: border-color var(--transition-fast);
}

.source-form__logo-pick:hover,
.source-form__logo-pick:focus-within {
  border-color: var(--color-text);
}

.source-form__logo-image {
  width: 100%;
  height: 100%;
  object-fit: contain;
}

.source-form__logo-text {
  display: flex;
  flex: 1;
  flex-direction: column;
  min-width: 0;
}

.source-form__logo-title {
  font-weight: 600;
}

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
