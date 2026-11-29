<script setup lang="ts">
const { title, text } = defineProps<{
  title: string
  text?: string
}>()
</script>

<template>
  <section class="base-empty-state">
    <h2 class="base-empty-state__title">
      {{ title }}
    </h2>
    <p
      v-if="text"
      class="base-empty-state__text"
    >
      {{ text }}
    </p>
    <slot />
  </section>
</template>

<style scoped>
.base-empty-state {
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: var(--space-2);
  padding: var(--space-7) var(--space-5);
  border: 1.5px dashed var(--color-text-disabled);
  border-radius: var(--radius-card);
  text-align: center;
}

.base-empty-state__title {
  margin: 0;
  font-size: var(--text-section-title);
  font-weight: 600;
}

.base-empty-state__text {
  margin: 0;
  color: var(--color-text-muted);
}
</style>
