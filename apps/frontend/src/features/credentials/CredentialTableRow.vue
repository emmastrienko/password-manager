<script setup lang="ts">
import {
  Copy,
  Eye,
  EyeOff,
  MessageSquareText,
  Pencil,
  RefreshCw,
  Trash2,
  UserPlus,
  Users,
  Wand2,
} from '@lucide/vue'
import { computed, reactive, ref } from 'vue'
import { useI18n } from 'vue-i18n'
import { RouterLink } from 'vue-router'

import type { Credential } from '@/api/types'
import BaseActionMenu, { type ActionMenuItem } from '@/components/BaseActionMenu.vue'
import BaseBadge from '@/components/BaseBadge.vue'
import BaseButton from '@/components/BaseButton.vue'
import BaseComboboxSelect from '@/components/BaseComboboxSelect.vue'
import BaseConfirmDialog from '@/components/BaseConfirmDialog.vue'
import BaseIconButton from '@/components/BaseIconButton.vue'
import RelativeTime from '@/components/RelativeTime.vue'
import { useErrorMessage } from '@/composables/useErrorMessage'
import { useToastStore } from '@/composables/useToastStore'
import { useClientOptions } from '@/features/clients/queries'
import { useDeleteCredential, useUpdateCredential } from '@/features/credentials/queries'
import { useRevealedPassword } from '@/features/credentials/useRevealedPassword'
import RotateAction from '@/features/rotation/RotateAction.vue'
import SourceLogo from '@/features/sources/SourceLogo.vue'
import { sourcesApi } from '@/features/sources/api'

/**
 * One account row: masked password with show/copy, and for admins inline edit with
 * confirmation. `showSource` adds a source column for lists that span sources;
 * `readonly` is the view of a user the password was granted to. With `userCount`
 * (the source page) the row also shows who has access and offers to add someone.
 */
const {
  credential,
  showSource = false,
  readonly = false,
  userCount,
} = defineProps<{
  credential: Credential
  showSource?: boolean
  readonly?: boolean
  userCount?: number
}>()

const emit = defineEmits<{ openComment: [credential: Credential]; openAccess: [credential: Credential] }>()

const { t } = useI18n()
const toast = useToastStore()
const errorMessage = useErrorMessage()

const revealed = useRevealedPassword(() => credential.id)

async function guarded(action: () => Promise<unknown>, success?: string): Promise<boolean> {
  try {
    await action()
    if (success) toast.success(success)
    return true
  } catch (error) {
    toast.error(errorMessage(error))
    return false
  }
}

// ---- Inline edit (login, password, client), saved after confirmation ----
const editing = ref(false)
const draft = reactive({ login: '', password: '', clientId: '' })
const confirmOpen = ref(false)
const generating = ref(false)
const updateCredential = useUpdateCredential()

const clientOptions = useClientOptions(editing)
const clientSelectOptions = computed(() => [
  { value: '', label: t('credentials.noClient') },
  ...clientOptions.value,
])

const loginId = `credential-login-${credential.id}`
const passwordId = `credential-password-${credential.id}`

function startEdit(): void {
  revealed.hide()
  draft.login = credential.login
  draft.password = ''
  draft.clientId = credential.client?.id ?? ''
  editing.value = true
}

function cancelEdit(): void {
  editing.value = false
  draft.password = ''
}

async function generate(): Promise<void> {
  generating.value = true
  await guarded(async () => {
    draft.password = (await sourcesApi.generatePassword(credential.source_id)).password
  })
  generating.value = false
}

const changes = computed(() => ({
  ...(draft.login.trim() && draft.login.trim() !== credential.login
    ? { login: draft.login.trim() }
    : {}),
  ...(draft.password ? { password: draft.password } : {}),
  ...(draft.clientId !== (credential.client?.id ?? '') ? { client_id: draft.clientId || null } : {}),
}))
const hasChanges = computed(() => Object.keys(changes.value).length > 0)

async function save(): Promise<void> {
  const saved = await guarded(
    () => updateCredential.mutateAsync({ credential, data: changes.value }),
    t('credentials.toast.saved'),
  )
  confirmOpen.value = false
  if (saved) cancelEdit()
}

// ---- Delete ----
const deleteOpen = ref(false)
const deleteCredential = useDeleteCredential()

async function confirmDelete(): Promise<void> {
  if (await guarded(() => deleteCredential.mutateAsync(credential), t('credentials.toast.deleted'))) {
    deleteOpen.value = false
  }
}

// ---- Less frequent actions live in "⋯", so delete is never one slip away from edit ----
const rotateOpen = ref(false)

const menuItems = computed<ActionMenuItem[]>(() => [
  ...(credential.status === 'rotation_pending'
    ? []
    : [
        {
          label: t('rotation.start.credential.button'),
          icon: RefreshCw,
          select: () => (rotateOpen.value = true),
        },
      ]),
  {
    label: t('credentials.actions.delete'),
    icon: Trash2,
    danger: true,
    select: () => (deleteOpen.value = true),
  },
])
</script>

<template>
  <tr :class="['credential-table-row', { 'credential-table-row--editing': editing }]">
    <td v-if="showSource">
      <RouterLink
        v-if="!readonly"
        :to="{ name: 'source-detail', params: { sourceId: credential.source_id } }"
        class="credential-table-row__source"
      >
        <SourceLogo :source="credential.source" />
        {{ credential.source.name }}
      </RouterLink>
      <span
        v-else
        class="credential-table-row__source"
      >
        <SourceLogo :source="credential.source" />
        {{ credential.source.name }}
      </span>
    </td>

    <td>
      <template v-if="editing">
        <label
          :for="loginId"
          class="visually-hidden"
        >{{ t('credentials.form.login') }}</label>
        <input
          :id="loginId"
          v-model="draft.login"
          class="credential-table-row__input"
          autocomplete="off"
          @keydown.esc="cancelEdit"
        >
      </template>
      <span
        v-else
        class="credential-table-row__login"
      >{{ credential.login }}</span>
      <BaseBadge
        v-if="credential.status === 'rotation_pending'"
        tone="amber"
        class="credential-table-row__badge"
      >
        {{ t('credentials.status.rotation_pending') }}
      </BaseBadge>
    </td>

    <td>
      <BaseComboboxSelect
        v-if="editing"
        v-model="draft.clientId"
        :options="clientSelectOptions"
        :label="t('credentials.columns.client')"
      />
      <BaseBadge
        v-else-if="credential.client"
        tone="purple"
        class="credential-table-row__client"
        :title="credential.client.full_name"
      >
        <span class="credential-table-row__client-name">{{ credential.client.full_name }}</span>
      </BaseBadge>
      <span
        v-else
        class="credential-table-row__muted"
      >—</span>
    </td>

    <td>
      <div
        v-if="editing"
        class="credential-table-row__password-edit"
      >
        <label
          :for="passwordId"
          class="visually-hidden"
        >{{ t('credentials.form.password') }}</label>
        <input
          :id="passwordId"
          v-model="draft.password"
          class="credential-table-row__input credential-table-row__input--mono"
          :placeholder="t('credentials.form.passwordKeep')"
          autocomplete="off"
          spellcheck="false"
          @keydown.esc="cancelEdit"
        >
        <BaseIconButton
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
      <div
        v-else
        class="credential-table-row__password"
      >
        <code
          class="credential-table-row__secret"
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
      </div>
    </td>

    <td class="credential-table-row__muted credential-table-row__nowrap">
      <RelativeTime :value="credential.password_changed_at" />
    </td>

    <td v-if="userCount !== undefined">
      <div class="credential-table-row__access">
        <button
          type="button"
          class="credential-table-row__people"
          :title="t('credentials.access.open')"
          :aria-label="t('credentials.access.count', { n: userCount }, userCount)"
          @click="emit('openAccess', credential)"
        >
          <Users
            :size="14"
            aria-hidden="true"
          />
          {{ userCount }}
        </button>
        <BaseIconButton
          :label="t('credentials.access.add')"
          @click="emit('openAccess', credential)"
        >
          <UserPlus
            :size="16"
            aria-hidden="true"
          />
        </BaseIconButton>
      </div>
    </td>

    <td>
      <div class="credential-table-row__actions">
        <template v-if="editing">
          <BaseButton
            variant="secondary"
            @click="cancelEdit"
          >
            {{ t('credentials.actions.cancel') }}
          </BaseButton>
          <BaseButton
            :disabled="!hasChanges"
            @click="confirmOpen = true"
          >
            {{ t('credentials.actions.save') }}
          </BaseButton>
        </template>
        <template v-else>
          <BaseIconButton
            v-if="!readonly || credential.has_comment"
            :label="t('credentials.actions.comment')"
            :class="{ 'credential-table-row__has-comment': credential.has_comment }"
            @click="emit('openComment', credential)"
          >
            <MessageSquareText
              :size="16"
              aria-hidden="true"
            />
          </BaseIconButton>
          <template v-if="!readonly">
            <BaseIconButton
              :label="t('credentials.actions.edit')"
              @click="startEdit"
            >
              <Pencil
                :size="16"
                aria-hidden="true"
              />
            </BaseIconButton>
            <BaseActionMenu
              :label="t('credentials.actions.more')"
              :items="menuItems"
            />
          </template>
        </template>
      </div>

      <template v-if="!readonly">
        <RotateAction
          :id="credential.id"
          v-model:open="rotateOpen"
          kind="credential"
          :name="credential.login"
          bare
        />
        <BaseConfirmDialog
          v-model:open="confirmOpen"
          :title="t('credentials.confirmSave.title')"
          :text="t('credentials.confirmSave.text', { login: credential.login })"
          :confirm-label="t('credentials.confirmSave.confirm')"
          :pending="updateCredential.isPending.value"
          @confirm="save"
        />
        <BaseConfirmDialog
          v-model:open="deleteOpen"
          danger
          :title="t('credentials.confirmDelete.title', { login: credential.login })"
          :text="t('credentials.confirmDelete.text', { login: credential.login, source: credential.source.name })"
          :confirm-label="t('credentials.confirmDelete.confirm')"
          :pending="deleteCredential.isPending.value"
          @confirm="confirmDelete"
        />
      </template>
    </td>
  </tr>
</template>

<style scoped>
.credential-table-row td {
  height: var(--table-row-height);
  padding: var(--space-2) var(--space-4);
  border-top: 1px solid var(--color-divider);
}

.credential-table-row--editing td {
  background: var(--color-panel);
}

.credential-table-row__source {
  display: inline-flex;
  align-items: center;
  gap: var(--space-3);
  color: var(--color-text);
  font-weight: 600;
  text-decoration: none;
}

.credential-table-row__access {
  display: flex;
  align-items: center;
  gap: var(--space-1);
}

/* "👥 2": opens the list of people with access. */
.credential-table-row__people {
  display: inline-flex;
  align-items: center;
  gap: var(--space-1);
  min-width: 44px;
  height: 28px;
  padding: 0 var(--space-2);
  border: 0;
  border-radius: var(--radius-pill);
  background: var(--color-blue-bg);
  color: var(--color-blue-text);
  font: inherit;
  font-size: var(--text-small);
  font-weight: 600;
  cursor: pointer;
}

.credential-table-row__people:hover {
  filter: brightness(0.96);
}

.credential-table-row__login {
  font-weight: 600;
}

.credential-table-row__badge {
  margin-left: var(--space-2);
}

/* Long client names end in "…"; the full name is in the tooltip. */
.credential-table-row__client {
  max-width: 200px;
}

.credential-table-row__client-name {
  min-width: 0;
  overflow: hidden;
  text-overflow: ellipsis;
}

.credential-table-row__password,
.credential-table-row__password-edit,
.credential-table-row__actions {
  display: flex;
  align-items: center;
  gap: var(--space-2);
}

.credential-table-row__actions {
  justify-content: flex-end;
}

.credential-table-row__secret {
  min-width: 12ch;
  font-family: var(--font-mono);
  font-size: var(--text-password);
  word-break: break-all;
}

.credential-table-row__input {
  width: 100%;
  min-width: 160px;
  height: var(--icon-button-size);
  padding: 0 var(--space-3);
  border: 1.5px solid transparent;
  border-radius: var(--radius-pill);
  background: var(--color-card);
}

.credential-table-row__input:focus {
  outline: var(--focus-ring-input);
  outline-offset: 0;
}

.credential-table-row__input--mono {
  font-family: var(--font-mono);
  font-size: var(--text-password);
}

.credential-table-row__muted {
  color: var(--color-text-muted);
}

.credential-table-row__nowrap {
  white-space: nowrap;
}

.credential-table-row__has-comment {
  background: var(--color-purple-bg);
  color: var(--color-purple-text);
}
</style>
