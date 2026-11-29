<script setup lang="ts">
import { Search } from '@lucide/vue'

const { placeholder, label } = defineProps<{
  placeholder?: string
  label: string
}>()

const value = defineModel<string>({ required: true })
</script>

<template>
  <label class="base-search-input">
    <Search
      :size="16"
      class="base-search-input__icon"
      aria-hidden="true"
    />
    <span class="visually-hidden">{{ label }}</span>
    <input
      v-model="value"
      type="search"
      class="base-search-input__input"
      :placeholder="placeholder"
    >
  </label>
</template>

<style scoped>
.base-search-input {
  display: flex;
  flex: 1 1 280px;
  align-items: center;
  gap: var(--space-2);
  height: var(--control-height);
  padding: 0 var(--space-4);
  border: 1.5px solid transparent;
  border-radius: var(--radius-pill);
  background: var(--color-card);
}

.base-search-input:focus-within {
  border: var(--border-input-focus);
}

.base-search-input__icon {
  flex: none;
  color: var(--color-text-muted);
}

.base-search-input__input {
  flex: 1;
  min-width: 0;
  border: 0;
  background: transparent;
  outline: none;
}

.base-search-input__input::placeholder {
  color: var(--color-text-muted);
}
</style>

<style>
/* Dialogs are white: the field takes the grey of the page so it stays visible. */
[role='dialog'] .base-search-input {
  background: var(--color-panel);
}
</style>
