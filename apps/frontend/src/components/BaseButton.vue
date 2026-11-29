<script setup lang="ts">
/**
 * `outline` and `ghost` are the quiet variants for actions repeated on every table row,
 * where a solid button per row would be the loudest thing on the page. `success` is the
 * row action that is due now (e.g. confirm, once the admin has started on that row).
 */
type ButtonVariant = 'primary' | 'secondary' | 'danger' | 'outline' | 'ghost' | 'success'

const {
  variant = 'primary',
  size = 'medium',
  type = 'button',
  disabled = false,
  form,
} = defineProps<{
  variant?: ButtonVariant
  /** `small` fits inside a table row. */
  size?: 'medium' | 'small'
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
    :class="['base-button', `base-button--${variant}`, `base-button--${size}`]"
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

.base-button--success {
  background: var(--color-success);
  color: var(--color-primary-text);
}

.base-button--outline {
  background: transparent;
  box-shadow: inset 0 0 0 1.5px var(--color-text);
  color: var(--color-text);
  transition:
    background-color var(--transition-fast),
    color var(--transition-fast);
}

.base-button--outline:hover:not(:disabled) {
  background: var(--color-primary);
  color: var(--color-primary-text);
}

.base-button--ghost {
  background: transparent;
  color: var(--color-text-muted);
  transition:
    background-color var(--transition-fast),
    color var(--transition-fast);
}

.base-button--ghost:hover:not(:disabled) {
  background: var(--color-panel);
  color: var(--color-text);
}

.base-button--small {
  gap: var(--space-1);
  height: 32px;
  padding: 0 var(--space-3);
  font-size: var(--text-small);
}

/* Disabled keeps its look, faded: the action stays recognisable instead of
   turning into a grey pill that reads like an input field. */
.base-button:disabled {
  cursor: not-allowed;
  opacity: var(--disabled-opacity);
}
</style>
