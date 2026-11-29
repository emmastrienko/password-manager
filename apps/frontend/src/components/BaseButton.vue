<script setup lang="ts">
type ButtonVariant = 'primary' | 'secondary' | 'danger'

const { variant = 'primary', type = 'button', disabled = false, form } = defineProps<{
  variant?: ButtonVariant
  type?: 'button' | 'submit'
  disabled?: boolean
  /** Id of the form to submit when the button sits outside it (e.g. a dialog footer). */
  form?: string
}>()
</script>

<template>
  <button
    :type="type"
    :form="form"
    :disabled="disabled"
    :class="['base-button', `base-button--${variant}`]"
  >
    <slot />
  </button>
</template>

<style scoped>
.base-button {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  gap: var(--space-2);
  height: var(--control-height);
  padding: 0 var(--space-5);
  border: 0;
  border-radius: var(--radius-pill);
  font-size: var(--text-body);
  font-weight: 600;
  cursor: pointer;
}

.base-button--primary {
  background: var(--color-primary);
  color: var(--color-primary-text);
}

.base-button--secondary {
  background: var(--color-panel);
  color: var(--color-text);
}

.base-button--danger {
  background: var(--color-danger);
  color: var(--color-primary-text);
}

/* Disabled keeps its look, faded: the action stays recognisable instead of
   turning into a grey pill that reads like an input field. */
.base-button:disabled {
  cursor: not-allowed;
  opacity: var(--disabled-opacity);
}
</style>
