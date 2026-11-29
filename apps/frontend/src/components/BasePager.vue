<script setup lang="ts">
import { computed } from 'vue'
import { useI18n } from 'vue-i18n'

import BaseButton from '@/components/BaseButton.vue'

/** "1–50 з 120" with previous/next buttons; hidden when everything fits on one page. */
const { offset, pageSize, total } = defineProps<{
  offset: number
  pageSize: number
  total: number
}>()

const emit = defineEmits<{ 'update:offset': [offset: number] }>()

const { t } = useI18n()

const range = computed(() => ({
  from: total ? offset + 1 : 0,
  to: Math.min(offset + pageSize, total),
  total,
}))
</script>

<template>
  <nav
    v-if="total > pageSize"
    class="base-pager"
    :aria-label="t('common.pagination')"
  >
    <span class="base-pager__info">{{ t('common.pageInfo', range) }}</span>
    <BaseButton
      variant="secondary"
      :disabled="offset === 0"
      @click="emit('update:offset', Math.max(0, offset - pageSize))"
    >
      {{ t('common.prev') }}
    </BaseButton>
    <BaseButton
      variant="secondary"
      :disabled="offset + pageSize >= total"
      @click="emit('update:offset', offset + pageSize)"
    >
      {{ t('common.next') }}
    </BaseButton>
  </nav>
</template>

<style scoped>
.base-pager {
  display: flex;
  align-items: center;
  justify-content: flex-end;
  gap: var(--space-2);
  margin-top: var(--space-4);
}

.base-pager__info {
  color: var(--color-text-muted);
}
</style>
