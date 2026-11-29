<script setup lang="ts">
export type StatTone = 'blue' | 'purple' | 'green' | 'amber'

const { label, value, tone = 'blue' } = defineProps<{
  label: string
  value: number | string
  tone?: StatTone
}>()
</script>

<template>
  <div :class="['base-stat-card', `base-stat-card--${tone}`]">
    <span class="base-stat-card__value">{{ value }}</span>
    <span class="base-stat-card__label">{{ label }}</span>
  </div>
</template>

<style scoped>
.base-stat-card {
  display: flex;
  flex-direction: column;
  gap: var(--space-1);
  min-width: var(--stat-card-width);
  padding: var(--space-4) 18px;
  border-radius: var(--radius-card);
}

.base-stat-card__value {
  font-family: var(--font-display);
  font-size: var(--text-stat);
  font-weight: 700;
  line-height: 1.1;
}

.base-stat-card__label {
  font-size: var(--text-secondary);
}

.base-stat-card--blue {
  background: var(--color-blue-bg);
  color: var(--color-blue-text);
}

.base-stat-card--purple {
  background: var(--color-purple-bg);
  color: var(--color-purple-text);
}

.base-stat-card--green {
  background: var(--color-green-bg);
  color: var(--color-green-text);
}

.base-stat-card--amber {
  background: var(--color-amber-bg);
  color: var(--color-amber-text);
}
</style>
