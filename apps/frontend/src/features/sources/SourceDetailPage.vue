<script setup lang="ts">
import { ArrowLeft, ExternalLink, ImagePlus, Pencil, Trash2 } from '@lucide/vue'
import { computed, ref, useTemplateRef } from 'vue'
import { useI18n } from 'vue-i18n'
import { RouterLink, useRouter } from 'vue-router'

import BaseButton from '@/components/BaseButton.vue'
import BaseConfirmDialog from '@/components/BaseConfirmDialog.vue'
import BaseEmptyState from '@/components/BaseEmptyState.vue'
import { useErrorMessage } from '@/composables/useErrorMessage'
import { useToastStore } from '@/composables/useToastStore'
import CredentialTable from '@/features/credentials/CredentialTable.vue'
import SourceFormDialog from '@/features/sources/SourceFormDialog.vue'
import SourceLogo from '@/features/sources/SourceLogo.vue'
import RotateAction from '@/features/rotation/RotateAction.vue'
import { DEFAULT_POLICY } from '@/features/sources/policy'
import {
  useDeleteLogo,
  useDeleteSource,
  useSourceQuery,
  useUploadLogo,
} from '@/features/sources/queries'
import { displayHost } from '@/utils/format'

const { sourceId } = defineProps<{ sourceId: string }>()

const { t } = useI18n()
const router = useRouter()
const toast = useToastStore()
const errorMessage = useErrorMessage()

const { data: source, isPending, isError, error, refetch } = useSourceQuery(() => sourceId)

const editOpen = ref(false)
const deleteOpen = ref(false)

const deleteSource = useDeleteSource(() => sourceId)
const uploadLogo = useUploadLogo(() => sourceId)
const deleteLogo = useDeleteLogo(() => sourceId)

async function run(action: () => Promise<unknown>, success?: string): Promise<boolean> {
  try {
    await action()
    if (success) toast.success(success)
    return true
  } catch (caught) {
    toast.error(errorMessage(caught))
    return false
  }
}

async function confirmDelete(): Promise<void> {
  if (await run(() => deleteSource.mutateAsync(), t('sources.toast.deleted'))) {
    deleteOpen.value = false
    void router.replace({ name: 'sources' })
  }
}

const fileInput = useTemplateRef<HTMLInputElement>('fileInput')

async function onLogoSelected(event: Event): Promise<void> {
  const input = event.target as HTMLInputElement
  const file = input.files?.[0]
  input.value = ''
  if (file) await run(() => uploadLogo.mutateAsync(file), t('sources.toast.logoUpdated'))
}

const policySummary = computed(() => {
  const policy = source.value?.password_policy
  if (!policy) return t('sources.detail.defaultPolicy', { length: DEFAULT_POLICY.length })
  const classes = (['lowercase', 'uppercase', 'digits', 'symbols'] as const)
    .filter((key) => policy[key])
    .map((key) => t(`sources.form.${key}`))
  if (policy.exclude_ambiguous) classes.push(t('sources.form.excludeAmbiguous'))
  return [t('sources.detail.policySummary', { length: policy.length }), ...classes].join(' · ')
})
</script>

<template>
  <RouterLink
    :to="{ name: 'sources' }"
    class="source-detail-page__back"
  >
    <ArrowLeft
      :size="16"
      aria-hidden="true"
    />
    {{ t('sources.detail.back') }}
  </RouterLink>

  <p
    v-if="isPending"
    class="source-detail-page__muted"
  >
    {{ t('common.loading') }}
  </p>

  <BaseEmptyState
    v-else-if="isError || !source"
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
    <section class="source-detail-page__card source-detail-page__profile">
      <div class="source-detail-page__logo">
        <SourceLogo
          :source="source"
          large
        />
        <div class="source-detail-page__logo-actions">
          <input
            ref="fileInput"
            type="file"
            accept="image/png,image/jpeg,image/webp"
            class="visually-hidden"
            tabindex="-1"
            @change="onLogoSelected"
          >
          <BaseButton
            variant="secondary"
            :disabled="uploadLogo.isPending.value"
            @click="fileInput?.click()"
          >
            <ImagePlus
              :size="16"
              aria-hidden="true"
            />
            {{ t('sources.logo.upload') }}
          </BaseButton>
          <BaseButton
            v-if="source.has_logo"
            variant="secondary"
            :disabled="deleteLogo.isPending.value"
            @click="run(() => deleteLogo.mutateAsync(), t('sources.toast.logoRemoved'))"
          >
            {{ t('sources.logo.remove') }}
          </BaseButton>
          <span class="source-detail-page__hint">{{ t('sources.logo.hint') }}</span>
        </div>
      </div>

      <div class="source-detail-page__info">
        <div class="source-detail-page__heading">
          <h1 class="source-detail-page__name">
            {{ source.name }}
          </h1>
          <a
            v-if="source.url"
            :href="source.url"
            target="_blank"
            rel="noopener noreferrer"
            class="source-detail-page__url"
          >
            {{ displayHost(source.url) }}
            <ExternalLink
              :size="14"
              aria-hidden="true"
            />
          </a>
        </div>
        <dl class="source-detail-page__details">
          <div>
            <dt>{{ t('sources.columns.credentials') }}</dt>
            <dd>{{ source.credential_count }}</dd>
          </div>
          <div>
            <dt>{{ t('sources.detail.policy') }}</dt>
            <dd>{{ policySummary }}</dd>
          </div>
        </dl>
        <div class="source-detail-page__actions">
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
          <RotateAction
            v-if="source.credential_count"
            :id="source.id"
            kind="source"
            :name="source.name"
          />
        </div>
      </div>
    </section>

    <section class="source-detail-page__section">
      <h2 class="source-detail-page__section-title">
        {{ t('sources.detail.credentials') }}
      </h2>
      <CredentialTable :source-id="source.id" />
    </section>

    <section class="source-detail-page__card source-detail-page__danger">
      <div>
        <h2 class="source-detail-page__section-title">
          {{ t('sources.dangerZone.title') }}
        </h2>
        <p class="source-detail-page__muted">
          {{ t('sources.dangerZone.text', { count: source.credential_count }) }}
        </p>
      </div>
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
    </section>

    <SourceFormDialog
      v-model:open="editOpen"
      :source="source"
      @saved="toast.success(t('sources.edit.success'))"
    />
    <BaseConfirmDialog
      v-model:open="deleteOpen"
      danger
      :title="t('sources.confirmDelete.title')"
      :text="t('sources.confirmDelete.text')"
      :confirm-label="t('sources.confirmDelete.confirm')"
      :confirm-text="source.name"
      :confirm-text-label="t('sources.confirmDelete.label')"
      :pending="deleteSource.isPending.value"
      @confirm="confirmDelete"
    />
  </template>
</template>

<style scoped>
.source-detail-page__actions {
  display: flex;
  flex-wrap: wrap;
  gap: var(--space-3);
}

.source-detail-page__back {
  display: inline-flex;
  align-items: center;
  gap: var(--space-2);
  margin-bottom: var(--space-5);
  color: var(--color-text-muted);
  text-decoration: none;
}

.source-detail-page__card {
  padding: var(--space-5);
  background: var(--color-card);
  border-radius: var(--radius-card);
}

.source-detail-page__profile {
  display: flex;
  flex-wrap: wrap;
  gap: var(--space-6);
}

.source-detail-page__logo,
.source-detail-page__logo-actions {
  display: flex;
  flex-direction: column;
  align-items: flex-start;
  gap: var(--space-2);
}

.source-detail-page__logo {
  gap: var(--space-3);
}

.source-detail-page__hint {
  font-size: var(--text-small);
  color: var(--color-text-muted);
}

.source-detail-page__info {
  display: flex;
  flex: 1;
  flex-direction: column;
  gap: var(--space-5);
  min-width: 280px;
}

.source-detail-page__heading {
  display: flex;
  flex-direction: column;
  gap: var(--space-2);
}

.source-detail-page__name {
  margin: 0;
  font-family: var(--font-display);
  font-size: var(--text-page-title);
  font-weight: 700;
  line-height: 1.1;
}

.source-detail-page__url {
  display: inline-flex;
  align-items: center;
  gap: var(--space-1);
  width: fit-content;
  color: var(--color-blue-text);
  text-decoration: none;
}

.source-detail-page__details {
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(200px, 1fr));
  gap: var(--space-4);
  margin: 0;
}

.source-detail-page__details dt {
  font-size: var(--text-small);
  color: var(--color-text-muted);
}

.source-detail-page__details dd {
  margin: var(--space-1) 0 0;
}

.source-detail-page__section {
  margin-top: var(--space-6);
}

.source-detail-page__section-title {
  margin: 0 0 var(--space-3);
  font-family: var(--font-display);
  font-size: var(--text-section-title);
  font-weight: 600;
}

.source-detail-page__danger {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  justify-content: space-between;
  gap: var(--space-4);
  margin-top: var(--space-6);
  border: 1.5px solid var(--color-danger-border);
}

.source-detail-page__danger .source-detail-page__section-title {
  color: var(--color-danger);
}

.source-detail-page__muted {
  margin: 0;
  color: var(--color-text-muted);
}
</style>
