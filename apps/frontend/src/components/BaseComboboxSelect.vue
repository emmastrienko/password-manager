<script setup lang="ts">
import { Check, ChevronDown } from '@lucide/vue'
import {
  ComboboxAnchor,
  ComboboxContent,
  ComboboxEmpty,
  ComboboxInput,
  ComboboxItem,
  ComboboxItemIndicator,
  ComboboxPortal,
  ComboboxRoot,
  ComboboxTrigger,
  ComboboxViewport,
} from 'reka-ui'
import { computed } from 'vue'
import { useI18n } from 'vue-i18n'

export interface SelectOption {
  value: string
  label: string
}

/**
 * A filter select with built-in search, as required for every filter in the app.
 * Click anywhere on the field to open it, then type to narrow the options.
 */
const { options, label, placeholder } = defineProps<{
  options: SelectOption[]
  label: string
  placeholder?: string
}>()

/** Empty string means "no filter". */
const value = defineModel<string>({ required: true })

const { t } = useI18n()

const selected = computed<SelectOption | undefined>({
  get: () => options.find((option) => option.value === value.value),
  set: (option) => {
    value.value = option?.value ?? ''
  },
})

const displayValue = (option: SelectOption | undefined): string => option?.label ?? ''

/** The field shows the chosen label; selecting it lets typing replace it as a search. */
function selectText(event: FocusEvent): void {
  ;(event.target as HTMLInputElement).select()
}
</script>

<template>
  <ComboboxRoot
    v-model="selected"
    class="base-combobox-select"
    :reset-search-term-on-blur="true"
    open-on-click
    by="value"
  >
    <ComboboxAnchor class="base-combobox-select__anchor">
      <ComboboxInput
        class="base-combobox-select__input"
        :aria-label="label"
        :placeholder="placeholder ?? label"
        :display-value="displayValue"
        @focus="selectText"
      />
      <ComboboxTrigger
        class="base-combobox-select__trigger"
        :aria-label="label"
      >
        <ChevronDown
          :size="16"
          aria-hidden="true"
        />
      </ComboboxTrigger>
    </ComboboxAnchor>

    <ComboboxPortal>
      <ComboboxContent
        class="base-combobox-select__content"
        position="popper"
        :side-offset="6"
      >
        <ComboboxViewport>
          <ComboboxEmpty class="base-combobox-select__empty">
            {{ t('common.nothingFound') }}
          </ComboboxEmpty>
          <ComboboxItem
            v-for="option in options"
            :key="option.value"
            :value="option"
            class="base-combobox-select__item"
          >
            {{ option.label }}
            <ComboboxItemIndicator>
              <Check
                :size="16"
                aria-hidden="true"
              />
            </ComboboxItemIndicator>
          </ComboboxItem>
        </ComboboxViewport>
      </ComboboxContent>
    </ComboboxPortal>
  </ComboboxRoot>
</template>

<style scoped>
.base-combobox-select__anchor {
  display: flex;
  align-items: center;
  height: var(--control-height);
  padding: 0 var(--space-2) 0 var(--space-4);
  border: 1.5px solid transparent;
  border-radius: var(--radius-pill);
  background: var(--color-card);
}

.base-combobox-select__anchor:focus-within {
  border: var(--border-input-focus);
}

.base-combobox-select__input {
  width: 160px;
  border: 0;
  background: transparent;
  outline: none;
}

.base-combobox-select__input::placeholder {
  color: var(--color-text-muted);
}

.base-combobox-select__trigger {
  display: inline-grid;
  place-items: center;
  width: var(--icon-button-size);
  height: var(--icon-button-size);
  border: 0;
  border-radius: var(--radius-pill);
  background: transparent;
  color: var(--color-text-muted);
  cursor: pointer;
}
</style>

<!--
  The list is rendered in <body> through a portal, where scoped styles do not apply;
  the BEM class names keep these rules to this component.
-->
<style>
.base-combobox-select__content {
  /* Positioned so the z-index applies: Reka copies it onto the floating wrapper. */
  position: relative;
  z-index: var(--z-popover);
  min-width: var(--reka-combobox-trigger-width);
  max-height: var(--popover-max-height);
  overflow-y: auto;
  padding: var(--space-2);
  background: var(--color-card);
  border-radius: var(--radius-card);
  box-shadow: var(--color-popover-shadow);
}

.base-combobox-select__item {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: var(--space-2);
  padding: var(--space-2) var(--space-3);
  border-radius: var(--radius-icon-button);
  cursor: pointer;
}

.base-combobox-select__item[data-highlighted] {
  background: var(--color-panel);
}

.base-combobox-select__empty {
  padding: var(--space-2) var(--space-3);
  color: var(--color-text-muted);
}
</style>
