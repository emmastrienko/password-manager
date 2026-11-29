<script setup lang="ts">
import { ref } from 'vue'
import { useI18n } from 'vue-i18n'

import ProductBadge from '@/components/ProductBadge.vue'

/**
 * The product-family lockup shared with the Tasks app: the Xpro logo, then the product
 * name in a small pill. The logo is the official `xpro.svg`, served from
 * `public/brand/xpro.svg`; until that file is in place a text wordmark stands in.
 */
const { t } = useI18n()

const LOGO_URL = `${import.meta.env.BASE_URL}brand/xpro.svg`
const logoMissing = ref(false)
</script>

<template>
  <span
    class="brand-lockup"
    role="img"
    :aria-label="t('app.brand')"
  >
    <img
      v-if="!logoMissing"
      :src="LOGO_URL"
      alt=""
      class="brand-lockup__logo"
      @error="logoMissing = true"
    >
    <span
      v-else
      class="brand-lockup__wordmark"
      aria-hidden="true"
    >{{ t('app.company') }}</span>
    <ProductBadge
      class="brand-lockup__product"
      :label="t('app.product')"
      aria-hidden="true"
    />
  </span>
</template>

<style scoped>
.brand-lockup {
  display: inline-flex;
  align-items: center;
}

.brand-lockup__logo {
  display: block;
  /* A layout may size the logo by width instead (e.g. the sidebar). */
  width: var(--brand-logo-width, auto);
  height: var(--brand-logo-height);
}

.brand-lockup__wordmark {
  font-family: var(--font-display);
  font-size: var(--text-section-title);
  font-weight: 700;
  line-height: 1;
  color: var(--color-text-on-dark);
}

.brand-lockup__product {
  /* Stuck onto the logo: overlaps its bottom-right corner, a little below centre. */
  margin-left: -8px;
  top: 8px;
}
</style>
