<script setup lang="ts">
import { computed } from 'vue'
import { useI18n } from 'vue-i18n'

import type { SourceRef } from '@/api/types'
import { useBlobUrl } from '@/composables/useBlobUrl'
import { useSourceLogoQuery } from '@/features/sources/queries'

/** The uploaded logo, or the first letter of the name on a pastel tile. */
const { source, large = false } = defineProps<{ source: SourceRef; large?: boolean }>()

const { t } = useI18n()
const { data: logo } = useSourceLogoQuery(() => source)
const src = useBlobUrl(() => (source.has_logo ? logo.value : null))

const letter = computed(() => source.name.trim().charAt(0).toUpperCase())
</script>

<template>
  <span :class="['source-logo', { 'source-logo--large': large }]">
    <img
      v-if="src"
      :src="src"
      :alt="t('sources.logoAlt', { name: source.name })"
      class="source-logo__image"
    >
    <span
      v-else
      aria-hidden="true"
    >{{ letter }}</span>
  </span>
</template>

<style scoped>
.source-logo {
  display: inline-grid;
  flex: none;
  place-items: center;
  width: var(--avatar-size);
  height: var(--avatar-size);
  overflow: hidden;
  border-radius: var(--radius-icon-button);
  background: var(--color-blue-bg);
  color: var(--color-blue-text);
  font-weight: 700;
}

.source-logo--large {
  width: var(--avatar-size-large);
  height: var(--avatar-size-large);
  border-radius: var(--radius-card);
  font-family: var(--font-display);
  font-size: var(--text-page-title);
}

.source-logo__image {
  width: 100%;
  height: 100%;
  object-fit: contain;
  background: var(--color-card);
}
</style>
