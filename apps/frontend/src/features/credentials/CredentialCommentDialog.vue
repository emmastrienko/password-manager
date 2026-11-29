<script setup lang="ts">
import { Pencil } from '@lucide/vue'
import { computed, defineAsyncComponent, ref, watch } from 'vue'
import { useI18n } from 'vue-i18n'

import type { Credential } from '@/api/types'
import BaseButton from '@/components/BaseButton.vue'
import BaseDialog from '@/components/BaseDialog.vue'
import { useErrorMessage } from '@/composables/useErrorMessage'
import { useToastStore } from '@/composables/useToastStore'
import { credentialsApi } from '@/features/credentials/api'
import { useUpdateCredential } from '@/features/credentials/queries'

// The editor (ProseMirror) is heavy; load it only when editing starts.
const BaseRichTextEditor = defineAsyncComponent(() => import('@/components/BaseRichTextEditor.vue'))

/**
 * Shows and edits the encrypted comment. Opening it is a reveal (audited). The HTML
 * comes back sanitized by the server's allowlist, so rendering it is safe.
 */
const { credential, readonly = false } = defineProps<{
  credential: Credential
  readonly?: boolean
}>()

const open = defineModel<boolean>('open', { required: true })

const { t } = useI18n()
const toast = useToastStore()
const errorMessage = useErrorMessage()

const comment = ref<string | null>(null)
const loading = ref(false)
const error = ref('')
const editing = ref(false)
const draft = ref('')

watch(
  open,
  async (isOpen) => {
    comment.value = null
    editing.value = false
    error.value = ''
    if (!isOpen) return
    loading.value = true
    try {
      comment.value = (await credentialsApi.reveal(credential.id)).comment
    } catch (caught) {
      error.value = errorMessage(caught)
    } finally {
      loading.value = false
    }
  },
  { immediate: true },
)

function startEdit(): void {
  draft.value = comment.value ?? ''
  editing.value = true
}

const updateCredential = useUpdateCredential()
const pending = computed(() => updateCredential.isPending.value)

async function save(): Promise<void> {
  try {
    await updateCredential.mutateAsync({ credential, data: { comment: draft.value || null } })
    toast.success(t('credentials.comment.saved'))
    open.value = false
  } catch (caught) {
    error.value = errorMessage(caught)
  }
}
</script>

<template>
  <BaseDialog
    v-model:open="open"
    wide
    :title="t('credentials.comment.title', { login: credential.login })"
  >
    <p
      v-if="loading"
      class="credential-comment__muted"
    >
      {{ t('common.loading') }}
    </p>
    <BaseRichTextEditor
      v-else-if="editing"
      v-model="draft"
      :label="t('credentials.form.comment')"
      :hint="t('credentials.form.commentHint')"
    />
    <!-- eslint-disable vue/no-v-html -- server-sanitized allowlist HTML (see credentials/comments.py) -->
    <div
      v-else-if="comment"
      class="credential-comment__body"
      v-html="comment"
    />
    <!-- eslint-enable vue/no-v-html -->
    <p
      v-else-if="!error"
      class="credential-comment__muted"
    >
      {{ t('credentials.comment.empty') }}
    </p>
    <p
      v-if="error"
      class="credential-comment__error"
      role="alert"
    >
      {{ error }}
    </p>

    <template #footer>
      <template v-if="editing">
        <BaseButton
          variant="secondary"
          @click="editing = false"
        >
          {{ t('common.cancel') }}
        </BaseButton>
        <BaseButton
          :disabled="pending"
          @click="save"
        >
          {{ pending ? t('common.saving') : t('common.save') }}
        </BaseButton>
      </template>
      <template v-else>
        <BaseButton
          v-if="!readonly"
          variant="secondary"
          :disabled="loading || Boolean(error)"
          @click="startEdit"
        >
          <Pencil
            :size="16"
            aria-hidden="true"
          />
          {{ t('credentials.comment.edit') }}
        </BaseButton>
        <BaseButton @click="open = false">
          {{ t('common.close') }}
        </BaseButton>
      </template>
    </template>
  </BaseDialog>
</template>

<style scoped>
.credential-comment__body {
  padding: var(--space-4);
  border-radius: var(--radius-icon-button);
  background: var(--color-panel);
  overflow-wrap: anywhere;
}

.credential-comment__body :deep(p) {
  margin: 0 0 var(--space-2);
}

.credential-comment__body :deep(p:last-child) {
  margin-bottom: 0;
}

.credential-comment__body :deep(a) {
  color: var(--color-blue-text);
}

.credential-comment__muted {
  margin: 0;
  color: var(--color-text-muted);
}

.credential-comment__error {
  margin: 0;
  color: var(--color-danger);
}
</style>
