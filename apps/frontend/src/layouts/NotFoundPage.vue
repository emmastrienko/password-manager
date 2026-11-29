<script setup lang="ts">
import { useI18n } from 'vue-i18n'
import { RouterLink } from 'vue-router'

import BaseEmptyState from '@/components/BaseEmptyState.vue'

const { t } = useI18n()
</script>

<template>
  <BaseEmptyState
    :title="t('notFound.title')"
    :text="t('notFound.text')"
  >
    <RouterLink :to="{ name: 'sources' }">
      {{ t('notFound.back') }}
    </RouterLink>
  </BaseEmptyState>
</template>
