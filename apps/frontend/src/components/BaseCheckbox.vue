<script setup lang="ts">
import { Check } from '@lucide/vue'

const { label, disabled = false } = defineProps<{ label: string; disabled?: boolean }>()

const checked = defineModel<boolean>({ required: true })
</script>

<template>
  <label :class="['base-checkbox', { 'base-checkbox--disabled': disabled }]">
    <input
      v-model="checked"
      type="checkbox"
      class="base-checkbox__input"
      :disabled="disabled"
    >
    <span
      class="base-checkbox__box"
      aria-hidden="true"
    >
      <Check
        v-if="checked"
        :size="14"
      />
    </span>
    {{ label }}
  </label>
</template>

<style scoped>
.base-checkbox {
  position: relative;
  display: inline-flex;
  align-items: center;
  gap: var(--space-2);
  cursor: pointer;
}

.base-checkbox--disabled {
  cursor: not-allowed;
  opacity: var(--disabled-opacity);
}

.base-checkbox__input {
  position: absolute;
  opacity: 0;
  pointer-events: none;
}

.base-checkbox__box {
  display: inline-grid;
  flex: none;
  place-items: center;
  width: 18px;
  height: 18px;
  border: 1.5px solid var(--color-text-muted);
  border-radius: 6px;
  background: var(--color-card);
}

.base-checkbox__input:checked + .base-checkbox__box {
  border-color: var(--color-primary);
  background: var(--color-primary);
  color: var(--color-primary-text);
}

.base-checkbox__input:focus-visible + .base-checkbox__box {
  outline: var(--focus-ring);
  outline-offset: var(--focus-ring-offset);
}
</style>
