<script setup lang="ts">
/** 32×32 icon button used in tables (reveal, copy, generate). The label is required for a11y. */
const { label, disabled = false } = defineProps<{
  label: string
  disabled?: boolean
}>()
</script>

<template>
  <button
    type="button"
    class="base-icon-button"
    :aria-label="label"
    :title="label"
    :disabled="disabled"
  >
    <slot />
  </button>
</template>

<style scoped>
.base-icon-button {
  display: inline-grid;
  flex: none;
  place-items: center;
  width: var(--icon-button-size);
  height: var(--icon-button-size);
  border: 0;
  border-radius: var(--radius-icon-button);
  background: var(--color-icon-button-bg);
  color: var(--color-text);
  cursor: pointer;
}

.base-icon-button:disabled {
  color: var(--color-text-disabled);
  cursor: not-allowed;
}
</style>
