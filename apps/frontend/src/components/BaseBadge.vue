<script setup lang="ts">
export type BadgeTone = 'blue' | 'purple' | 'green' | 'amber' | 'neutral'

/** Status badge: a dot plus a text label, so meaning never relies on colour alone. */
const { tone = 'neutral' } = defineProps<{ tone?: BadgeTone }>()
</script>

<template>
  <span :class="['base-badge', `base-badge--${tone}`]">
    <span
      class="base-badge__dot"
      aria-hidden="true"
    />
    <slot />
  </span>
</template>

<style scoped>
.base-badge {
  display: inline-flex;
  align-items: center;
  gap: 6px;
  padding: var(--space-1) var(--space-3);
  border-radius: var(--radius-pill);
  font-size: var(--text-small);
  font-weight: 500;
  white-space: nowrap;
}

.base-badge__dot {
  width: 6px;
  height: 6px;
  border-radius: 50%;
  background: currentcolor;
}

.base-badge--blue {
  background: var(--color-blue-bg);
  color: var(--color-blue-text);
}

.base-badge--purple {
  background: var(--color-purple-bg);
  color: var(--color-purple-text);
}

.base-badge--green {
  background: var(--color-green-bg);
  color: var(--color-green-text);
}

.base-badge--amber {
  background: var(--color-amber-bg);
  color: var(--color-amber-text);
}

.base-badge--neutral {
  background: var(--color-panel);
  color: var(--color-text-muted);
}
</style>
