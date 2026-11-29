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
      {{ toast.message }}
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
  max-width: 360px;
  padding: var(--space-3) var(--space-4);
  border-radius: var(--radius-card);
  background: var(--color-primary);
  color: var(--color-primary-text);
  cursor: pointer;
}

.app-toaster__toast--error {
  background: var(--color-danger);
}
</style>
