<script setup lang="ts">
import { computed } from 'vue'

import { useNow } from '@/composables/useNow'
import { formatFullDateTime, formatRelative } from '@/utils/format'

/** "2 год тому", with the exact date and time on hover and for assistive tech. */
const { value } = defineProps<{ value: string | null | undefined }>()

const now = useNow()
const label = computed(() => formatRelative(value, now.value))
</script>

<template>
  <time
    v-if="value"
    :datetime="value"
    :title="formatFullDateTime(value) ?? undefined"
  >{{ label }}</time>
</template>
