<script setup lang="ts">
import { storeToRefs } from 'pinia'

import { useToastStore } from '@/composables/useToastStore'

const toastStore = useToastStore()
const { toasts } = storeToRefs(toastStore)
</script>

<template>
  <div
    class="app-toaster"
    role="status"
    aria-live="polite"
  >
    <div
      v-for="toast in toasts"
      :key="toast.id"
      :class="['app-toaster__toast', `app-toaster__toast--${toast.tone}`]"
      @click="toastStore.dismiss(toast.id)"
    >
      <span>{{ toast.message }}</span>
      <button
        v-if="toast.action"
        type="button"
        class="app-toaster__action"
        @click.stop="toastStore.runAction(toast)"
      >
        {{ toast.action.label }}
      </button>
    </div>
  </div>
</template>

<style scoped>
.app-toaster {
  position: fixed;
  right: var(--space-5);
  bottom: var(--space-5);
  z-index: var(--z-toast);
  display: flex;
  flex-direction: column;
  gap: var(--space-2);
}

.app-toaster__toast {
  display: flex;
  align-items: center;
  gap: var(--space-4);
  max-width: 360px;
  padding: var(--space-3) var(--space-4);
  border-radius: var(--radius-card);
  background: var(--color-primary);
  color: var(--color-primary-text);
  cursor: pointer;
}

.app-toaster__action {
  flex-shrink: 0;
  margin-left: auto;
  padding: var(--space-1) var(--space-3);
  border: 0;
  border-radius: var(--radius-pill);
  background: rgb(255 255 255 / 16%);
  color: inherit;
  font: inherit;
  font-weight: 600;
  cursor: pointer;
}

.app-toaster__action:hover {
  background: rgb(255 255 255 / 26%);
}

.app-toaster__action:focus-visible {
  outline: var(--focus-ring-on-dark);
}

.app-toaster__toast--error {
  background: var(--color-danger);
}
</style>
