<script setup lang="ts">
import { ArrowLeft, Camera, ExternalLink, Pencil, Trash2, X } from '@lucide/vue'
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

// ---- Logo: the logo itself is the control; removal waits a few seconds for "Скасувати" ----
const fileInput = useTemplateRef<HTMLInputElement>('fileInput')
const LOGO_UNDO_MS = 5_000
const logoRemoving = ref(false)
let logoRemovalTimer: ReturnType<typeof setTimeout> | undefined

/** The source as shown: a logo being removed already looks removed. */
const shownSource = computed(() =>
  source.value ? { ...source.value, has_logo: source.value.has_logo && !logoRemoving.value } : null,
)

function cancelLogoRemoval(): void {
  clearTimeout(logoRemovalTimer)
  logoRemovalTimer = undefined
  logoRemoving.value = false
}

async function commitLogoRemoval(): Promise<void> {
  logoRemovalTimer = undefined
  // The request goes out even if the page was left meanwhile; only "Скасувати" stops it.
  await run(() => deleteLogo.mutateAsync())
  logoRemoving.value = false
}

function removeLogo(): void {
  logoRemoving.value = true
  logoRemovalTimer = setTimeout(() => void commitLogoRemoval(), LOGO_UNDO_MS)
  toast.success(t('sources.logo.removed'), {
    durationMs: LOGO_UNDO_MS,
    action: { label: t('sources.logo.undo'), run: cancelLogoRemoval },
  })
}

async function onLogoSelected(event: Event): Promise<void> {
  const input = event.target as HTMLInputElement
  const file = input.files?.[0]
  input.value = ''
  if (!file) return
  cancelLogoRemoval() // a new logo replaces the one waiting to be removed
  await run(() => uploadLogo.mutateAsync(file), t('sources.toast.logoUpdated'))
}

// "20 символів · усі класи": short enough to stay on one line.
const POLICY_CLASSES = ['lowercase', 'uppercase', 'digits', 'symbols'] as const

const policySummary = computed(() => {
  const policy = source.value?.password_policy ?? DEFAULT_POLICY
  const classes = POLICY_CLASSES.filter((key) => policy[key])
  const parts = [
    t('sources.detail.policyLength', { n: policy.length }, policy.length),
    classes.length === POLICY_CLASSES.length
      ? t('sources.detail.policyAll')
      : classes.map((key) => t(`sources.policyShort.${key}`)).join(' '),
  ]
  if (policy.exclude_ambiguous) parts.push(t('sources.detail.policyNoAmbiguous'))
  return parts.join(' · ')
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

  <template v-else-if="shownSource">
    <section class="source-detail-page__card source-detail-page__profile">
      <div class="source-detail-page__logo">
        <button
          type="button"
          class="source-detail-page__logo-change"
          :aria-label="t('sources.logo.changeLabel')"
          :title="t('sources.logo.changeLabel')"
          :aria-busy="uploadLogo.isPending.value"
          :disabled="uploadLogo.isPending.value"
          @click="fileInput?.click()"
        >
          <SourceLogo
            :source="shownSource"
            large
          />
          <span
            :class="[
              'source-detail-page__logo-overlay',
              { 'source-detail-page__logo-overlay--busy': uploadLogo.isPending.value },
            ]"
            aria-hidden="true"
          >
            <Camera :size="20" />
            {{ uploadLogo.isPending.value ? t('common.loading') : t('sources.logo.change') }}
          </span>
        </button>
        <button
          v-if="shownSource.has_logo"
          type="button"
          class="source-detail-page__logo-remove"
          :aria-label="t('sources.logo.remove')"
          :title="t('sources.logo.remove')"
          @click="removeLogo"
        >
          <X
            :size="14"
            aria-hidden="true"
          />
        </button>
        <input
          ref="fileInput"
          type="file"
          accept="image/png,image/jpeg,image/webp"
          class="visually-hidden"
          tabindex="-1"
          aria-hidden="true"
          @change="onLogoSelected"
        >
      </div>

      <div class="source-detail-page__info">
        <div class="source-detail-page__heading">
          <h1 class="source-detail-page__name">
            {{ shownSource.name }}
          </h1>
          <a
            v-if="shownSource.url"
            :href="shownSource.url"
            target="_blank"
            rel="noopener noreferrer"
            class="source-detail-page__url"
          >
            {{ displayHost(shownSource.url) }}
            <ExternalLink
              :size="14"
              aria-hidden="true"
            />
          </a>
        </div>
        <dl class="source-detail-page__details">
          <div>
            <dt>{{ t('sources.columns.credentials') }}</dt>
            <dd>{{ shownSource.credential_count }}</dd>
          </div>
          <div>
            <dt>{{ t('sources.detail.policy') }}</dt>
            <dd>{{ policySummary }}</dd>
          </div>
        </dl>
      </div>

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
          v-if="shownSource.credential_count"
          :id="shownSource.id"
          kind="source"
          :name="shownSource.name"
          :count="shownSource.credential_count"
        />
      </div>
    </section>

    <section class="source-detail-page__section">
      <h2 class="source-detail-page__section-title">
        {{ t('sources.detail.credentials') }}
      </h2>
      <CredentialTable :source-id="shownSource.id" />
    </section>

    <section class="source-detail-page__card source-detail-page__danger">
      <div>
        <h2 class="source-detail-page__section-title">
          {{ t('sources.dangerZone.title') }}
        </h2>
        <p class="source-detail-page__muted">
          {{ t('sources.dangerZone.text', { count: shownSource.credential_count }) }}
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
      :source="shownSource"
      @saved="toast.success(t('sources.edit.success'))"
    />
    <BaseConfirmDialog
      v-model:open="deleteOpen"
      danger
      :title="t('sources.confirmDelete.title')"
      :text="t('sources.confirmDelete.text')"
      :confirm-label="t('sources.confirmDelete.confirm')"
      :confirm-text="shownSource.name"
      :confirm-text-label="t('sources.confirmDelete.label', { name: shownSource.name })"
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

/* logo | name, link, stats | actions */
.source-detail-page__profile {
  display: grid;
  grid-template-columns: auto minmax(0, 1fr) auto;
  align-items: start;
  gap: var(--space-6);
}

.source-detail-page__actions {
  justify-content: flex-end;
}

/* ---- Logo as the control: hover shows "Змінити", the corner ✕ removes it ---- */
.source-detail-page__logo {
  position: relative;
}

.source-detail-page__logo-change {
  position: relative;
  display: block;
  padding: 0;
  border: 0;
  border-radius: var(--radius-card);
  background: none;
  cursor: pointer;
}

.source-detail-page__logo-change:focus-visible {
  outline: var(--focus-ring);
  outline-offset: var(--focus-ring-offset);
}

.source-detail-page__logo-change:disabled {
  cursor: progress;
}

.source-detail-page__logo-overlay {
  position: absolute;
  inset: 0;
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  gap: var(--space-1);
  border-radius: var(--radius-card);
  background: rgb(14 14 16 / 60%);
  color: #fff;
  font-size: var(--text-small);
  font-weight: 600;
  opacity: 0;
  transition: opacity var(--transition-fast);
}

.source-detail-page__logo-change:hover .source-detail-page__logo-overlay,
.source-detail-page__logo-change:focus-visible .source-detail-page__logo-overlay,
.source-detail-page__logo-overlay--busy {
  opacity: 1;
}

.source-detail-page__logo-remove {
  position: absolute;
  top: -8px;
  right: -8px;
  display: inline-grid;
  place-items: center;
  width: 28px;
  height: 28px;
  padding: 0;
  border: 0;
  border-radius: 50%;
  background: var(--color-card);
  box-shadow: var(--color-popover-shadow);
  color: var(--color-text-muted);
  cursor: pointer;
  opacity: 0;
  transition:
    opacity var(--transition-fast),
    color var(--transition-fast);
}

.source-detail-page__logo:hover .source-detail-page__logo-remove,
.source-detail-page__logo-remove:focus-visible {
  opacity: 1;
}

.source-detail-page__logo-remove:hover {
  color: var(--color-danger);
}

.source-detail-page__logo-remove:focus-visible {
  outline: var(--focus-ring);
}

/* Touch screens have no hover: keep both controls in sight. */
@media (hover: none) {
  .source-detail-page__logo-remove {
    opacity: 1;
  }

  .source-detail-page__logo-overlay {
    inset: auto 0 0;
    flex-direction: row;
    padding: var(--space-1) 0;
    border-radius: 0 0 var(--radius-card) var(--radius-card);
    opacity: 1;
  }
}

.source-detail-page__info {
  display: flex;
  flex-direction: column;
  gap: var(--space-5);
  min-width: 0;
}

@media (max-width: 900px) {
  .source-detail-page__profile {
    grid-template-columns: auto minmax(0, 1fr);
  }

  .source-detail-page__actions {
    grid-column: 1 / -1;
    justify-content: flex-start;
  }
}

@media (max-width: 560px) {
  .source-detail-page__profile {
    grid-template-columns: minmax(0, 1fr);
  }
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
