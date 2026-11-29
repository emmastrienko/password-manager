<script setup lang="ts">
import type { ZxcvbnFactory } from '@zxcvbn-ts/core'
import { computed, onMounted, ref, shallowRef } from 'vue'
import { useI18n } from 'vue-i18n'
import { useRouter } from 'vue-router'

import BaseButton from '@/components/BaseButton.vue'
import BaseTextField from '@/components/BaseTextField.vue'
import { useErrorMessage } from '@/composables/useErrorMessage'
import { useToastStore } from '@/composables/useToastStore'
import PasswordStrengthMeter from '@/features/auth/PasswordStrengthMeter.vue'
import {
  assess,
  loadChecker,
  MIN_PASSWORD_LENGTH,
  personalInputs,
} from '@/features/auth/passwordRules'
import { useAuthStore } from '@/features/auth/useAuthStore'

const { t } = useI18n()
const router = useRouter()
const auth = useAuthStore()
const toast = useToastStore()
const errorMessage = useErrorMessage()

const current = ref('')
const next = ref('')
const repeat = ref('')
const error = ref('')
const pending = ref(false)

const checker = shallowRef<ZxcvbnFactory | null>(null)
onMounted(async () => {
  checker.value = await loadChecker()
})

const inputs = computed(() => personalInputs(auth.user?.login, auth.user?.full_name))
const assessment = computed(() => assess(next.value, inputs.value, checker.value))

// "Too short" is only shown after typing stops being obviously in progress (on blur).
const nextTouched = ref(false)
const nextError = computed(() => {
  const issue = assessment.value.issue
  if (!next.value || !issue) return ''
  if (issue === 'password_too_short' && !nextTouched.value) return ''
  return t(`errors.${issue}`)
})
const repeatError = computed(() =>
  repeat.value && repeat.value !== next.value ? t('auth.changePassword.mismatch') : '',
)
const canSubmit = computed(
  () =>
    !pending.value &&
    current.value !== '' &&
    assessment.value.issue === null &&
    assessment.value.score !== null &&
    next.value === repeat.value,
)

async function submit(): Promise<void> {
  if (!canSubmit.value) return
  pending.value = true
  error.value = ''
  try {
    await auth.changePassword(current.value, next.value)
    toast.success(t('auth.changePassword.success'))
    await router.replace({ name: 'home' })
  } catch (caught) {
    error.value = errorMessage(caught)
  } finally {
    pending.value = false
  }
}

async function logout(): Promise<void> {
  await auth.logout().catch(() => undefined)
  await router.replace({ name: 'login' })
}
</script>

<template>
  <form
    class="change-password-page"
    novalidate
    @submit.prevent="submit"
  >
    <h1 class="change-password-page__title">
      {{ t('auth.changePassword.title') }}
    </h1>
    <p class="change-password-page__subtitle">
      {{ t('auth.changePassword.subtitle') }}
    </p>

    <!-- Lets password managers associate the new password with the right account. -->
    <input
      type="text"
      class="visually-hidden"
      autocomplete="username"
      :value="auth.user?.login"
      tabindex="-1"
      aria-hidden="true"
      readonly
    >
    <BaseTextField
      v-model="current"
      type="password"
      :label="t('auth.changePassword.current')"
      autocomplete="current-password"
      monospace
      required
    />
    <div
      class="change-password-page__new"
      @focusout="nextTouched = true"
    >
      <BaseTextField
        v-model="next"
        type="password"
        :label="t('auth.changePassword.new')"
        :hint="t('auth.changePassword.hint', { min: MIN_PASSWORD_LENGTH })"
        :error="nextError"
        autocomplete="new-password"
        monospace
        required
      />
      <PasswordStrengthMeter
        v-if="next"
        :score="assessment.score"
      />
    </div>
    <BaseTextField
      v-model="repeat"
      type="password"
      :label="t('auth.changePassword.repeat')"
      :error="repeatError"
      autocomplete="new-password"
      monospace
      required
    />

    <p
      v-if="error"
      class="change-password-page__error"
      role="alert"
    >
      {{ error }}
    </p>

    <BaseButton
      type="submit"
      :disabled="!canSubmit"
    >
      {{ pending ? t('common.saving') : t('auth.changePassword.submit') }}
    </BaseButton>
    <BaseButton
      variant="secondary"
      @click="logout"
    >
      {{ t('nav.logout') }}
    </BaseButton>
  </form>
</template>

<style scoped>
.change-password-page {
  display: flex;
  flex-direction: column;
  gap: var(--space-4);
  width: 100%;
  max-width: 400px;
  padding: var(--space-6);
  background: var(--color-card);
  border-radius: var(--radius-card);
}

.change-password-page__title {
  margin: 0;
  font-family: var(--font-display);
  font-size: var(--text-page-title);
  font-weight: 700;
}

.change-password-page__subtitle {
  margin: 0 0 var(--space-2);
  color: var(--color-text-muted);
}

.change-password-page__new {
  display: flex;
  flex-direction: column;
  gap: var(--space-2);
}

.change-password-page__error {
  margin: 0;
  color: var(--color-danger);
}
</style>
