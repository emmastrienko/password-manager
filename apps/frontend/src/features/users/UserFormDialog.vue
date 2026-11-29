<script setup lang="ts">
import { ShieldCheck } from '@lucide/vue'
import { computed, reactive, ref, watch } from 'vue'
import { useI18n } from 'vue-i18n'

import { ApiError } from '@/api/http'
import type { User, UserCreated, UserRole } from '@/api/types'
import BaseButton from '@/components/BaseButton.vue'
import BaseDialog from '@/components/BaseDialog.vue'
import BaseSegmentedControl from '@/components/BaseSegmentedControl.vue'
import BaseTextField from '@/components/BaseTextField.vue'
import { useErrorMessage } from '@/composables/useErrorMessage'
import { useCreateUser, useUpdateUser } from '@/features/users/queries'
import { USER_ROLES } from '@/features/users/presentation'

/** Creates a user, or edits one when `user` is given. */
const { user, canChangeRole = true } = defineProps<{
  user?: User
  canChangeRole?: boolean
}>()

const emit = defineEmits<{ created: [result: UserCreated]; updated: [user: User] }>()

const open = defineModel<boolean>('open', { required: true })

const { t } = useI18n()
const errorMessage = useErrorMessage()

const form = reactive({ fullName: '', login: '', phone: '', role: 'user' as UserRole })
const errors = reactive({ fullName: '', login: '', form: '' })
const submitted = ref(false)

watch(
  open,
  (isOpen) => {
    if (!isOpen) return
    form.fullName = user?.full_name ?? ''
    form.login = user?.login ?? ''
    form.phone = user?.phone ?? ''
    form.role = user?.role ?? 'user'
    Object.assign(errors, { fullName: '', login: '', form: '' })
    submitted.value = false
  },
  { immediate: true },
)

const roleOptions = computed(() =>
  USER_ROLES.map((role) => ({
    value: role,
    label: t(`users.role.${role}`),
    // Admin rights are a weighty change, so the choice is coloured, not just toggled.
    ...(role === 'admin' ? { tone: 'purple' as const } : {}),
  })),
)

const createUser = useCreateUser()
const updateUser = useUpdateUser(() => user?.id ?? '')
const pending = computed(() => createUser.isPending.value || updateUser.isPending.value)

function validate(): boolean {
  errors.fullName = form.fullName.trim() ? '' : t('users.form.fullNameRequired')
  errors.login = form.login.trim() ? '' : t('users.form.loginRequired')
  return !errors.fullName && !errors.login
}

async function submit(): Promise<void> {
  submitted.value = true
  errors.form = ''
  if (!validate()) return

  const data = {
    full_name: form.fullName.trim(),
    login: form.login.trim(),
    phone: form.phone.trim() || null,
    ...(canChangeRole ? { role: form.role } : {}),
  }
  try {
    if (user) {
      emit('updated', await updateUser.mutateAsync(data))
    } else {
      emit('created', await createUser.mutateAsync({ role: form.role, ...data }))
    }
    open.value = false
  } catch (error) {
    if (error instanceof ApiError && error.code === 'login_taken') {
      errors.login = errorMessage(error)
    } else {
      errors.form = errorMessage(error)
    }
  }
}

watch(form, () => {
  if (submitted.value) validate()
})
</script>

<template>
  <BaseDialog
    v-model:open="open"
    :title="user ? t('users.edit.title') : t('users.create.title')"
  >
    <form
      id="user-form"
      class="user-form"
      novalidate
      @submit.prevent="submit"
    >
      <BaseTextField
        v-model="form.fullName"
        :label="t('users.form.fullName')"
        :error="errors.fullName"
        autocomplete="off"
        required
      />
      <BaseTextField
        v-model="form.login"
        :label="t('users.form.login')"
        :hint="t('users.form.loginHint')"
        :error="errors.login"
        autocomplete="off"
        required
      />
      <BaseTextField
        v-model="form.phone"
        type="tel"
        :label="t('users.form.phone')"
        autocomplete="off"
      />
      <BaseSegmentedControl
        v-if="canChangeRole"
        v-model="form.role"
        :label="t('users.form.role')"
        :options="roleOptions"
      />
      <p
        v-if="canChangeRole && form.role === 'admin'"
        class="user-form__role-note"
      >
        <ShieldCheck
          :size="16"
          aria-hidden="true"
        />
        {{ t('users.form.adminNote') }}
      </p>
      <p
        v-if="errors.form"
        class="user-form__error"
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
        form="user-form"
        :disabled="pending"
      >
        {{ pending ? t('common.saving') : user ? t('users.edit.submit') : t('users.create.submit') }}
      </BaseButton>
    </template>
  </BaseDialog>
</template>

<style scoped>
.user-form__role-note {
  display: flex;
  align-items: flex-start;
  gap: var(--space-2);
  margin: 0;
  padding: var(--space-3) var(--space-4);
  border-radius: var(--radius-card);
  background: var(--color-purple-bg);
  color: var(--color-purple-text);
  font-size: var(--text-small);
}

.user-form__role-note svg {
  flex-shrink: 0;
  margin-top: 2px;
}

.user-form {
  display: flex;
  flex-direction: column;
  gap: var(--space-4);
}

.user-form__error {
  margin: 0;
  color: var(--color-danger);
}
</style>
