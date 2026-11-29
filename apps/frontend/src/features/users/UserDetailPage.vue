<script setup lang="ts">
import {
  ArrowLeft,
  ImagePlus,
  KeyRound,
  Lock,
  LockOpen,
  Pencil,
  Trash2,
  UserX,
} from '@lucide/vue'
import { computed, ref, useTemplateRef } from 'vue'
import { useI18n } from 'vue-i18n'
import { RouterLink, useRouter } from 'vue-router'

import BaseBadge from '@/components/BaseBadge.vue'
import BaseButton from '@/components/BaseButton.vue'
import BaseConfirmDialog from '@/components/BaseConfirmDialog.vue'
import BaseEmptyState from '@/components/BaseEmptyState.vue'
import { useErrorMessage } from '@/composables/useErrorMessage'
import { useToastStore } from '@/composables/useToastStore'
import { useAuthStore } from '@/features/auth/useAuthStore'
import UserAccessSection from '@/features/access/UserAccessSection.vue'
import OffboardDialog from '@/features/rotation/OffboardDialog.vue'
import RotateAction from '@/features/rotation/RotateAction.vue'
import TemporaryPasswordDialog from '@/features/users/TemporaryPasswordDialog.vue'
import UserAvatar from '@/features/users/UserAvatar.vue'
import UserFormDialog from '@/features/users/UserFormDialog.vue'
import { ROLE_TONE, STATUS_TONE } from '@/features/users/presentation'
import {
  useDeletePhoto,
  useDeleteUser,
  useResetPassword,
  useUpdateUser,
  useUploadPhoto,
  useUserQuery,
} from '@/features/users/queries'
import { formatDateTime } from '@/utils/format'

const { userId } = defineProps<{ userId: string }>()

const { t } = useI18n()
const router = useRouter()
const auth = useAuthStore()
const toast = useToastStore()
const errorMessage = useErrorMessage()

const { data: user, isPending, isError, error, refetch } = useUserQuery(() => userId)

const isSelf = computed(() => auth.user?.id === userId)
const isOffboarded = computed(() => user.value?.status === 'offboarded')
const isBlocked = computed(() => user.value?.status === 'blocked')

const editOpen = ref(false)
const resetOpen = ref(false)
const blockOpen = ref(false)
const deleteOpen = ref(false)
const offboardOpen = ref(false)
const temporaryPassword = ref('')
const passwordOpen = ref(false)

const updateUser = useUpdateUser(() => userId)
const resetPassword = useResetPassword(() => userId)
const deleteUser = useDeleteUser(() => userId)
const uploadPhoto = useUploadPhoto(() => userId)
const deletePhoto = useDeletePhoto(() => userId)

async function run(action: () => Promise<unknown>, success?: string): Promise<boolean> {
  try {
    await action()
    if (success) toast.success(success)
    return true
  } catch (error) {
    toast.error(errorMessage(error))
    return false
  }
}

async function confirmReset(): Promise<void> {
  await run(async () => {
    temporaryPassword.value = (await resetPassword.mutateAsync()).temporary_password
    resetOpen.value = false
    passwordOpen.value = true
  })
}

async function confirmBlock(): Promise<void> {
  const nextStatus = isBlocked.value ? 'active' : 'blocked'
  const message = isBlocked.value ? t('users.toast.unblocked') : t('users.toast.blocked')
  if (await run(() => updateUser.mutateAsync({ status: nextStatus }), message)) {
    blockOpen.value = false
  }
}

async function confirmDelete(): Promise<void> {
  if (await run(() => deleteUser.mutateAsync(), t('users.toast.deleted'))) {
    deleteOpen.value = false
    void router.replace({ name: 'users' })
  }
}

const fileInput = useTemplateRef<HTMLInputElement>('fileInput')

async function onPhotoSelected(event: Event): Promise<void> {
  const input = event.target as HTMLInputElement
  const file = input.files?.[0]
  input.value = ''
  if (file) await run(() => uploadPhoto.mutateAsync(file), t('users.toast.photoUpdated'))
}

const details = computed(() => {
  if (!user.value) return []
  return [
    { label: t('users.detail.login'), value: user.value.login, mono: true },
    { label: t('users.detail.phone'), value: user.value.phone ?? t('common.notSet') },
    {
      label: t('users.detail.lastLogin'),
      value: formatDateTime(user.value.last_login_at) ?? t('users.detail.never'),
    },
    { label: t('users.detail.createdAt'), value: formatDateTime(user.value.created_at) ?? '' },
  ]
})
</script>

<template>
  <RouterLink
    :to="{ name: 'users' }"
    class="user-detail-page__back"
  >
    <ArrowLeft
      :size="16"
      aria-hidden="true"
    />
    {{ t('users.title') }}
  </RouterLink>

  <p
    v-if="isPending"
    class="user-detail-page__muted"
  >
    {{ t('common.loading') }}
  </p>

  <BaseEmptyState
    v-else-if="isError || !user"
    :title="t('common.loadError')"
    :text="errorMessage(error)"
  >
    <BaseButton
      variant="secondary"
      @click="refetch()"
    >
      {{ t('common.retry') }}
    </BaseButton>
  </BaseEmptyState>

  <template v-else>
    <section class="user-detail-page__card user-detail-page__profile">
      <div class="user-detail-page__photo">
        <UserAvatar
          :user="user"
          large
        />
        <div
          v-if="!isOffboarded"
          class="user-detail-page__photo-actions"
        >
          <input
            ref="fileInput"
            type="file"
            accept="image/png,image/jpeg,image/webp"
            class="visually-hidden"
            tabindex="-1"
            @change="onPhotoSelected"
          >
          <BaseButton
            variant="secondary"
            :disabled="uploadPhoto.isPending.value"
            @click="fileInput?.click()"
          >
            <ImagePlus
              :size="16"
              aria-hidden="true"
            />
            {{ t('users.photo.upload') }}
          </BaseButton>
          <BaseButton
            v-if="user.has_photo"
            variant="secondary"
            :disabled="deletePhoto.isPending.value"
            @click="run(() => deletePhoto.mutateAsync(), t('users.toast.photoRemoved'))"
          >
            {{ t('users.photo.remove') }}
          </BaseButton>
          <span class="user-detail-page__hint">{{ t('users.photo.hint') }}</span>
        </div>
      </div>

      <div class="user-detail-page__info">
        <div class="user-detail-page__heading">
          <h1 class="user-detail-page__name">
            {{ user.full_name }}
          </h1>
          <div class="user-detail-page__badges">
            <BaseBadge :tone="STATUS_TONE[user.status]">
              {{ t(`users.status.${user.status}`) }}
            </BaseBadge>
            <BaseBadge :tone="ROLE_TONE[user.role]">
              {{ t(`users.role.${user.role}`) }}
            </BaseBadge>
          </div>
          <p
            v-if="isSelf"
            class="user-detail-page__muted"
          >
            {{ t('users.self') }}
          </p>
          <p
            v-if="isOffboarded"
            class="user-detail-page__muted"
          >
            {{ t('users.offboardedNote') }}
          </p>
        </div>

        <dl class="user-detail-page__details">
          <div
            v-for="item in details"
            :key="item.label"
          >
            <dt>{{ item.label }}</dt>
            <dd :class="{ 'user-detail-page__mono': item.mono }">
              {{ item.value }}
            </dd>
          </div>
          <div>
            <dt>{{ t('users.detail.password') }}</dt>
            <dd>{{ t('users.detail.passwordHidden') }}</dd>
          </div>
        </dl>

        <div
          v-if="!isOffboarded"
          class="user-detail-page__actions"
        >
          <BaseButton
            variant="secondary"
            @click="editOpen = true"
          >
            <Pencil
              :size="16"
              aria-hidden="true"
            />
            {{ t('common.edit') }}
          </BaseButton>
          <BaseButton
            variant="secondary"
            @click="resetOpen = true"
          >
            <KeyRound
              :size="16"
              aria-hidden="true"
            />
            {{ t('users.actions.resetPassword') }}
          </BaseButton>
          <BaseButton
            v-if="!isSelf"
            variant="secondary"
            @click="blockOpen = true"
          >
            <component
              :is="isBlocked ? LockOpen : Lock"
              :size="16"
              aria-hidden="true"
            />
            {{ isBlocked ? t('users.actions.unblock') : t('users.actions.block') }}
          </BaseButton>
          <RotateAction
            :id="user.id"
            kind="user"
            :name="user.full_name"
          />
        </div>
      </div>
    </section>

    <UserAccessSection :user="user" />

    <section
      v-if="!isSelf && !isOffboarded"
      class="user-detail-page__card user-detail-page__danger"
    >
      <div>
        <h2 class="user-detail-page__section-title">
          {{ t('users.dangerZone.title') }}
        </h2>
        <p class="user-detail-page__muted">
          {{ t('users.dangerZone.offboardText') }}
        </p>
        <p class="user-detail-page__muted">
          {{ t('users.dangerZone.deleteText') }}
        </p>
      </div>
      <div class="user-detail-page__danger-actions">
        <BaseButton
          variant="danger"
          @click="offboardOpen = true"
        >
          <UserX
            :size="16"
            aria-hidden="true"
          />
          {{ t('users.actions.offboard') }}
        </BaseButton>
        <BaseButton
          variant="danger"
          @click="deleteOpen = true"
        >
          <Trash2
            :size="16"
            aria-hidden="true"
          />
          {{ t('common.delete') }}
        </BaseButton>
      </div>
    </section>

    <OffboardDialog
      v-model:open="offboardOpen"
      :user="user"
    />

    <UserFormDialog
      v-model:open="editOpen"
      :user="user"
      :can-change-role="!isSelf"
      @updated="toast.success(t('users.edit.success'))"
    />
    <BaseConfirmDialog
      v-model:open="resetOpen"
      :title="t('users.confirm.resetPassword.title')"
      :text="t('users.confirm.resetPassword.text')"
      :confirm-label="t('users.confirm.resetPassword.confirm')"
      :pending="resetPassword.isPending.value"
      @confirm="confirmReset"
    />
    <BaseConfirmDialog
      v-model:open="blockOpen"
      :title="isBlocked ? t('users.confirm.unblock.title') : t('users.confirm.block.title')"
      :text="isBlocked ? t('users.confirm.unblock.text') : t('users.confirm.block.text')"
      :confirm-label="isBlocked ? t('users.confirm.unblock.confirm') : t('users.confirm.block.confirm')"
      :pending="updateUser.isPending.value"
      @confirm="confirmBlock"
    />
    <BaseConfirmDialog
      v-model:open="deleteOpen"
      danger
      :title="t('users.confirm.delete.title')"
      :text="t('users.confirm.delete.text')"
      :confirm-label="t('users.confirm.delete.confirm')"
      :confirm-text="user.full_name"
      :confirm-text-label="t('users.confirm.delete.label')"
      :pending="deleteUser.isPending.value"
      @confirm="confirmDelete"
    />
    <TemporaryPasswordDialog
      v-model:open="passwordOpen"
      :password="temporaryPassword"
    />
  </template>
</template>

<style scoped>
.user-detail-page__danger-actions {
  display: flex;
  flex-wrap: wrap;
  gap: var(--space-3);
}

.user-detail-page__back {
  display: inline-flex;
  align-items: center;
  gap: var(--space-2);
  margin-bottom: var(--space-5);
  color: var(--color-text-muted);
  text-decoration: none;
}

.user-detail-page__card {
  padding: var(--space-5);
  background: var(--color-card);
  border-radius: var(--radius-card);
}

.user-detail-page__profile {
  display: flex;
  flex-wrap: wrap;
  gap: var(--space-6);
}

.user-detail-page__photo {
  display: flex;
  flex-direction: column;
  align-items: flex-start;
  gap: var(--space-3);
}

.user-detail-page__photo-actions {
  display: flex;
  flex-direction: column;
  align-items: flex-start;
  gap: var(--space-2);
}

.user-detail-page__hint {
  font-size: var(--text-small);
  color: var(--color-text-muted);
}

.user-detail-page__info {
  display: flex;
  flex: 1;
  flex-direction: column;
  gap: var(--space-5);
  min-width: 280px;
}

.user-detail-page__heading {
  display: flex;
  flex-direction: column;
  gap: var(--space-2);
}

.user-detail-page__name {
  margin: 0;
  font-family: var(--font-display);
  font-size: var(--text-page-title);
  font-weight: 700;
  line-height: 1.1;
}

.user-detail-page__badges {
  display: flex;
  gap: var(--space-2);
}

.user-detail-page__details {
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(200px, 1fr));
  gap: var(--space-4);
  margin: 0;
}

.user-detail-page__details dt {
  font-size: var(--text-small);
  color: var(--color-text-muted);
}

.user-detail-page__details dd {
  margin: var(--space-1) 0 0;
}

.user-detail-page__mono {
  font-family: var(--font-mono);
}

.user-detail-page__actions {
  display: flex;
  flex-wrap: wrap;
  gap: var(--space-2);
}


.user-detail-page__section-title {
  margin: 0 0 var(--space-3);
  font-family: var(--font-display);
  font-size: var(--text-section-title);
  font-weight: 600;
}

.user-detail-page__danger {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  justify-content: space-between;
  gap: var(--space-4);
  margin-top: var(--space-6);
  border: 1.5px solid var(--color-danger-border);
}

.user-detail-page__danger .user-detail-page__section-title {
  color: var(--color-danger);
}

.user-detail-page__muted {
  margin: 0;
  color: var(--color-text-muted);
}
</style>
