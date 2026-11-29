<script setup lang="ts">
const { title, subtitle } = defineProps<{
  title: string
  subtitle?: string
}>()
</script>

<template>
  <header class="base-page-header">
    <div>
      <h1 class="base-page-header__title">
        {{ title }}
      </h1>
      <p
        v-if="subtitle"
        class="base-page-header__subtitle"
      >
        {{ subtitle }}
      </p>
    </div>
    <div class="base-page-header__actions">
      <slot name="actions" />
    </div>
  </header>
</template>

<style scoped>
.base-page-header {
  display: flex;
  flex-wrap: wrap; /* on narrow screens the actions move under the title */
  align-items: flex-end;
  justify-content: space-between;
  gap: var(--space-4);
  margin-bottom: var(--space-6);
}

.base-page-header__title {
  margin: 0;
  font-family: var(--font-display);
  font-size: var(--text-page-title);
  font-weight: 700;
  line-height: 1.1;
}

.base-page-header__subtitle {
  margin: var(--space-2) 0 0;
  font-family: var(--font-display);
  font-size: var(--text-section-title);
  font-weight: 600;
  color: var(--color-text-muted);
}

.base-page-header__actions {
  display: flex;
  flex-wrap: wrap;
  gap: var(--space-2);
}
</style>
