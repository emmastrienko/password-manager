<script setup lang="ts">
import { computed } from 'vue'
import { useI18n } from 'vue-i18n'

import type { User } from '@/api/types'
import { useBlobUrl } from '@/composables/useBlobUrl'
import { useUserPhotoQuery } from '@/features/users/queries'
import { initials } from '@/utils/format'

/**
 * The photo endpoint requires the access token, so it cannot be an <img src> URL;
 * the image is fetched as a blob and shown through a short-lived object URL.
 */
const { user, large = false } = defineProps<{ user: User; large?: boolean }>()

const { t } = useI18n()
const { data: photo } = useUserPhotoQuery(() => user)
const src = useBlobUrl(() => (user.has_photo ? photo.value : null))

const placeholder = computed(() => initials(user.full_name))
</script>

<template>
  <span :class="['user-avatar', { 'user-avatar--large': large }]">
    <img
      v-if="src"
      :src="src"
      :alt="t('users.photoAlt', { name: user.full_name })"
      class="user-avatar__image"
    >
    <span
      v-else
      aria-hidden="true"
    >{{ placeholder }}</span>
  </span>
</template>

<style scoped>
.user-avatar {
  display: inline-grid;
  flex: none;
  place-items: center;
  width: var(--avatar-size);
  height: var(--avatar-size);
  overflow: hidden;
  border-radius: 50%;
  background: var(--color-purple-bg);
  color: var(--color-purple-text);
  font-size: var(--text-small);
  font-weight: 600;
}

.user-avatar--large {
  width: var(--avatar-size-large);
  height: var(--avatar-size-large);
  font-family: var(--font-display);
  font-size: var(--text-section-title);
}

.user-avatar__image {
  width: 100%;
  height: 100%;
  object-fit: cover;
}
</style>
