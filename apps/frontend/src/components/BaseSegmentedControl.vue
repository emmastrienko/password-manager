<script setup lang="ts">
import { useId } from 'vue'

import type { SelectOption } from '@/components/BaseComboboxSelect.vue'

export interface SegmentedOption extends SelectOption {
  /** Colours the option when chosen, for choices that carry weight (e.g. the admin role). */
  tone?: 'purple'
}

/** A small single-choice pill group (radio semantics), e.g. for picking a role. */
const { options, label } = defineProps<{
  options: SegmentedOption[]
  label: string
}>()

const value = defineModel<string>({ required: true })

const name = useId()
</script>

<template>
  <fieldset class="base-segmented-control">
    <legend class="base-segmented-control__legend">
      {{ label }}
    </legend>
    <div class="base-segmented-control__options">
      <label
        v-for="option in options"
        :key="option.value"
        :class="[
          'base-segmented-control__option',
          { 'base-segmented-control__option--active': value === option.value },
          option.tone && value === option.value && `base-segmented-control__option--${option.tone}`,
        ]"
      >
        <input
          v-model="value"
          type="radio"
          class="visually-hidden"
          :name="name"
          :value="option.value"
        >
        {{ option.label }}
      </label>
    </div>
  </fieldset>
</template>

<style scoped>
.base-segmented-control {
  margin: 0;
  padding: 0;
  border: 0;
}

.base-segmented-control__legend {
  margin-bottom: var(--space-1);
  padding: 0;
  font-size: var(--text-secondary);
  color: var(--color-text-muted);
}

.base-segmented-control__options {
  display: inline-flex;
  gap: var(--space-1);
  padding: var(--space-1);
  border-radius: var(--radius-pill);
  background: var(--color-panel);
}

.base-segmented-control__option {
  padding: var(--space-2) var(--space-4);
  border-radius: var(--radius-pill);
  cursor: pointer;
  transition:
    background-color var(--transition-fast),
    color var(--transition-fast);
}

.base-segmented-control__option:focus-within {
  outline: var(--focus-ring);
  outline-offset: var(--focus-ring-offset);
}

.base-segmented-control__option--active {
  background: var(--color-card);
  font-weight: 600;
}
.base-segmented-control__option--purple {
  background: var(--color-purple-bg);
  color: var(--color-purple-text);
}
</style>
