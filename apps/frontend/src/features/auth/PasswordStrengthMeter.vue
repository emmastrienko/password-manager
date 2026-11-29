<script setup lang="ts">
import { computed } from 'vue'
import { useI18n } from 'vue-i18n'

import { MIN_STRENGTH_SCORE } from '@/features/auth/passwordRules'

/** Four segments filled by the zxcvbn score; the label says the same in words. */
const { score } = defineProps<{ score: number | null }>()

const { t } = useI18n()

const filled = computed(() => (score === null ? 0 : Math.max(1, score)))
const tone = computed(() => (score !== null && score >= MIN_STRENGTH_SCORE ? 'strong' : 'weak'))
</script>

<template>
  <div
    class="password-strength-meter"
    :class="`password-strength-meter--${tone}`"
  >
    <div
      class="password-strength-meter__bar"
      aria-hidden="true"
    >
      <span
        v-for="segment in 4"
        :key="segment"
        class="password-strength-meter__segment"
        :class="{ 'password-strength-meter__segment--on': segment <= filled }"
      />
    </div>
    <span
      v-if="score !== null"
      class="password-strength-meter__label"
      aria-live="polite"
    >
      {{ t('auth.strength.label') }}: {{ t(`auth.strength.score${score}`) }}
    </span>
  </div>
</template>

<style scoped>
.password-strength-meter {
  display: flex;
  flex-direction: column;
  gap: var(--space-1);
  padding: 0 var(--space-4);
}

.password-strength-meter__bar {
  display: grid;
  grid-template-columns: repeat(4, 1fr);
  gap: var(--space-1);
}

.password-strength-meter__segment {
  height: 4px;
  border-radius: var(--radius-pill);
  background: var(--color-divider);
}

.password-strength-meter--weak .password-strength-meter__segment--on {
  background: var(--color-amber-text);
}

.password-strength-meter--strong .password-strength-meter__segment--on {
  background: var(--color-green-text);
}

.password-strength-meter__label {
  font-size: var(--text-small);
  color: var(--color-text-muted);
}
</style>
