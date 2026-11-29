<script setup lang="ts">
import { Eye, EyeOff } from '@lucide/vue'
import { computed, ref, useId } from 'vue'
import { useI18n } from 'vue-i18n'

const {
  label,
  type = 'text',
  hint,
  error,
  autocomplete,
  required = false,
  monospace = false,
  min,
  max,
} = defineProps<{
  label: string
  /** `password` fields get a show/hide toggle. */
  type?: 'text' | 'password' | 'tel' | 'url' | 'number'
  hint?: string
  error?: string
  autocomplete?: string
  required?: boolean
  monospace?: boolean
  min?: number
  max?: number
}>()

const value = defineModel<string>({ required: true })

const { t } = useI18n()
const id = useId()

/** The icon shows the current state: closed eye while hidden, open eye while visible. */
const revealed = ref(false)
const isPassword = computed(() => type === 'password')
const inputType = computed(() => (isPassword.value && revealed.value ? 'text' : type))
</script>

<template>
  <div class="base-text-field">
    <label
      :for="id"
      class="base-text-field__label"
    >
      {{ label }}
    </label>
    <div class="base-text-field__control">
      <input
        :id="id"
        v-model="value"
        :type="inputType"
        :autocomplete="autocomplete"
        :required="required"
        :min="min"
        :max="max"
        :spellcheck="isPassword ? false : undefined"
        :aria-invalid="error ? 'true' : undefined"
        :aria-describedby="error || hint ? `${id}-note` : undefined"
        :class="[
          'base-text-field__input',
          {
            'base-text-field__input--mono': monospace,
            'base-text-field__input--with-toggle': isPassword,
          },
        ]"
      >
      <button
        v-if="isPassword"
        type="button"
        class="base-text-field__toggle"
        :aria-label="t('common.showPassword')"
        :title="revealed ? t('common.hidePassword') : t('common.showPassword')"
        :aria-pressed="revealed"
        :aria-controls="id"
        @click="revealed = !revealed"
      >
        <component
          :is="revealed ? Eye : EyeOff"
          :size="16"
          aria-hidden="true"
        />
      </button>
    </div>
    <p
      v-if="error || hint"
      :id="`${id}-note`"
      :class="['base-text-field__note', { 'base-text-field__note--error': error }]"
    >
      {{ error || hint }}
    </p>
  </div>
</template>

<style scoped>
.base-text-field {
  display: flex;
  flex-direction: column;
  gap: var(--space-1);
}

.base-text-field__label {
  font-size: var(--text-secondary);
  color: var(--color-text-muted);
}

.base-text-field__control {
  position: relative;
  display: flex;
}

.base-text-field__input {
  flex: 1;
  min-width: 0;
  height: var(--control-height);
  padding: 0 var(--space-4);
  border: 1.5px solid transparent;
  border-radius: var(--radius-pill);
  background: var(--color-panel);
  font-size: var(--text-body);
}

.base-text-field__input--with-toggle {
  padding-right: calc(var(--icon-button-size) + var(--space-3));
}

.base-text-field__input:focus {
  outline: var(--focus-ring-input);
  outline-offset: 0;
  background: var(--color-card);
}

.base-text-field__input[aria-invalid='true'] {
  border-color: var(--color-danger);
}

.base-text-field__input--mono {
  font-family: var(--font-mono);
  font-size: var(--text-password);
}

.base-text-field__toggle {
  position: absolute;
  top: 50%;
  right: var(--space-2);
  display: inline-grid;
  place-items: center;
  width: var(--icon-button-size);
  height: var(--icon-button-size);
  border: 0;
  border-radius: var(--radius-pill);
  background: transparent;
  color: var(--color-text-muted);
  cursor: pointer;
  transform: translateY(-50%);
}

.base-text-field__toggle:hover {
  color: var(--color-text);
}

.base-text-field__note {
  margin: 0;
  padding: 0 var(--space-4);
  font-size: var(--text-small);
  color: var(--color-text-muted);
}

.base-text-field__note--error {
  color: var(--color-danger);
}
</style>
