<script setup lang="ts">
import { ref } from 'vue'
import { useI18n } from 'vue-i18n'
import { useRoute, useRouter } from 'vue-router'

import BaseButton from '@/components/BaseButton.vue'
import BaseTextField from '@/components/BaseTextField.vue'
import { useErrorMessage } from '@/composables/useErrorMessage'
import { safeRedirect } from '@/features/auth/setup'
import { useAuthStore } from '@/features/auth/useAuthStore'

const { t } = useI18n()
const route = useRoute()
const router = useRouter()
const auth = useAuthStore()
const errorMessage = useErrorMessage()

const login = ref('')
const password = ref('')
const error = ref('')
const pending = ref(false)

async function submit(): Promise<void> {
  if (!login.value.trim() || !password.value) return
  pending.value = true
  error.value = ''
  try {
    await auth.login(login.value.trim(), password.value)
    // The route guard sends users with a temporary password to the change-password page.
    await router.replace(safeRedirect(route.query.redirect) ?? { name: 'home' })
  } catch (caught) {
    error.value = errorMessage(caught)
    password.value = ''
  } finally {
    pending.value = false
  }
}
</script>

<template>
  <form
    class="login-page"
    novalidate
    @submit.prevent="submit"
  >
    <header class="login-page__header">
      <h1 class="login-page__title">
        {{ t('auth.title') }}
      </h1>
      <p class="login-page__subtitle">
        {{ t('auth.subtitle') }}
      </p>
    </header>

    <p
      v-if="route.query.reason === 'idle' && !error"
      class="login-page__notice"
      role="status"
    >
      {{ t('auth.idleLogout') }}
    </p>

    <BaseTextField
      v-model="login"
      :label="t('auth.login')"
      autocomplete="username"
      required
    />
    <BaseTextField
      v-model="password"
      type="password"
      :label="t('auth.password')"
      autocomplete="current-password"
      monospace
      required
    />

    <p
      v-if="error"
      class="login-page__error"
      role="alert"
    >
      {{ error }}
    </p>

    <BaseButton
      type="submit"
      :disabled="pending || !login.trim() || !password"
    >
      {{ pending ? t('auth.submitting') : t('auth.submit') }}
    </BaseButton>
  </form>
</template>

<style scoped>
.login-page__notice {
  margin: 0;
  padding: var(--space-3) var(--space-4);
  border-radius: var(--radius-card);
  background: var(--color-amber-bg);
  color: var(--color-amber-text);
}

.login-page {
  display: flex;
  flex-direction: column;
  gap: var(--space-4);
  width: 100%;
  max-width: 400px;
  padding: var(--space-6);
  background: var(--color-card);
  border-radius: var(--radius-card);
}

.login-page__header {
  display: flex;
  flex-direction: column;
  gap: var(--space-2); /* title and subtitle read as one block */
  margin-bottom: var(--space-2); /* plus the form gap: more room before the fields */
}

.login-page__title {
  margin: 0;
  font-family: var(--font-display);
  font-size: var(--text-page-title);
  font-weight: 700;
}

.login-page__subtitle {
  margin: 0;
  color: var(--color-text-muted);
}

.login-page__error {
  margin: 0;
  color: var(--color-danger);
}
</style>
