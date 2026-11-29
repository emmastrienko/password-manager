<script setup lang="ts">
import { X } from '@lucide/vue'
import {
  DialogClose,
  DialogContent,
  DialogDescription,
  DialogOverlay,
  DialogPortal,
  DialogRoot,
  DialogTitle,
} from 'reka-ui'
import { useI18n } from 'vue-i18n'

const { title, description, wide = false } = defineProps<{
  title: string
  description?: string
  wide?: boolean
}>()

const open = defineModel<boolean>('open', { required: true })

const { t } = useI18n()
</script>

<template>
  <DialogRoot v-model:open="open">
    <DialogPortal>
      <DialogOverlay class="base-dialog__overlay" />
      <DialogContent :class="['base-dialog', { 'base-dialog--wide': wide }]">
        <header class="base-dialog__header">
          <DialogTitle class="base-dialog__title">
            {{ title }}
          </DialogTitle>
          <DialogClose
            class="base-dialog__close"
            :aria-label="t('common.close')"
          >
            <X
              :size="16"
              aria-hidden="true"
            />
          </DialogClose>
        </header>
        <DialogDescription
          v-if="description"
          class="base-dialog__description"
        >
          {{ description }}
        </DialogDescription>

        <div class="base-dialog__body">
          <slot />
        </div>

        <footer
          v-if="$slots.footer"
          class="base-dialog__footer"
        >
          <slot name="footer" />
        </footer>
      </DialogContent>
    </DialogPortal>
  </DialogRoot>
</template>

<style scoped>
.base-dialog__overlay {
  position: fixed;
  inset: 0;
  z-index: var(--z-dialog);
  background: var(--color-overlay);
}

.base-dialog {
  position: fixed;
  top: 50%;
  left: 50%;
  z-index: var(--z-dialog);
  display: flex;
  flex-direction: column;
  gap: var(--space-4);
  width: min(var(--dialog-width), calc(100vw - 2 * var(--space-4)));
  max-height: calc(100vh - 2 * var(--space-6));
  overflow-y: auto;
  padding: var(--space-5);
  background: var(--color-card);
  border-radius: var(--radius-card);
  transform: translate(-50%, -50%);
}

.base-dialog--wide {
  width: min(var(--dialog-width-wide), calc(100vw - 2 * var(--space-4)));
}

.base-dialog__header {
  display: flex;
  align-items: flex-start;
  justify-content: space-between;
  gap: var(--space-4);
}

.base-dialog__title {
  margin: 0;
  font-family: var(--font-display);
  font-size: var(--text-section-title);
  font-weight: 600;
}

.base-dialog__close {
  display: inline-grid;
  flex: none;
  place-items: center;
  width: var(--icon-button-size);
  height: var(--icon-button-size);
  border: 0;
  border-radius: var(--radius-icon-button);
  background: var(--color-icon-button-bg);
  cursor: pointer;
}

.base-dialog__description {
  margin: 0;
  color: var(--color-text-muted);
}

.base-dialog__body {
  display: flex;
  flex-direction: column;
  gap: var(--space-4);
}

.base-dialog__footer {
  display: flex;
  justify-content: flex-end;
  gap: var(--space-2);
}
</style>
