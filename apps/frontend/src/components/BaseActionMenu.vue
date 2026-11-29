<script setup lang="ts">
import { MoreHorizontal } from '@lucide/vue'
import {
  DropdownMenuContent,
  DropdownMenuItem,
  DropdownMenuPortal,
  DropdownMenuRoot,
  DropdownMenuSeparator,
  DropdownMenuTrigger,
} from 'reka-ui'
import type { Component } from 'vue'

import BaseIconButton from '@/components/BaseIconButton.vue'

export interface ActionMenuItem {
  label: string
  icon: Component
  select: () => void
  /** Destructive actions are coloured and set apart below a divider. */
  danger?: boolean
}

/** A "⋯" button with less frequent row actions, so risky ones are not one click away. */
const { label, items } = defineProps<{ label: string; items: ActionMenuItem[] }>()

function choose(item: ActionMenuItem): void {
  // Let the menu close and hand focus back first, so a dialog opened by the action keeps it.
  setTimeout(item.select)
}
</script>

<template>
  <DropdownMenuRoot :modal="false">
    <DropdownMenuTrigger as-child>
      <BaseIconButton :label="label">
        <MoreHorizontal
          :size="16"
          aria-hidden="true"
        />
      </BaseIconButton>
    </DropdownMenuTrigger>
    <DropdownMenuPortal>
      <DropdownMenuContent
        class="base-action-menu"
        align="end"
        :side-offset="6"
      >
        <template
          v-for="(item, index) in items"
          :key="item.label"
        >
          <DropdownMenuSeparator
            v-if="item.danger && index > 0"
            class="base-action-menu__separator"
          />
          <DropdownMenuItem
            :class="['base-action-menu__item', { 'base-action-menu__item--danger': item.danger }]"
            @select="choose(item)"
          >
            <component
              :is="item.icon"
              :size="16"
              aria-hidden="true"
            />
            {{ item.label }}
          </DropdownMenuItem>
        </template>
      </DropdownMenuContent>
    </DropdownMenuPortal>
  </DropdownMenuRoot>
</template>

<!--
  The menu is rendered in <body> through a portal, where scoped styles do not apply;
  the BEM class names keep these rules to this component.
-->
<style>
.base-action-menu {
  /* Positioned so the z-index applies: Reka copies it onto the floating wrapper. */
  position: relative;
  z-index: var(--z-popover);
  min-width: 200px;
  padding: var(--space-1);
  border-radius: var(--radius-card);
  background: var(--color-card);
  box-shadow: var(--color-popover-shadow);
}

.base-action-menu__item {
  display: flex;
  align-items: center;
  gap: var(--space-3);
  padding: var(--space-2) var(--space-3);
  border-radius: var(--radius-pill);
  color: var(--color-text);
  cursor: pointer;
  outline: none;
  user-select: none;
}

.base-action-menu__item[data-highlighted] {
  background: var(--color-panel);
}

.base-action-menu__item--danger {
  color: var(--color-danger);
}

.base-action-menu__item--danger[data-highlighted] {
  background: var(--color-danger-bg);
}

.base-action-menu__separator {
  height: 1px;
  margin: var(--space-1) var(--space-2);
  background: var(--color-divider);
}
</style>
