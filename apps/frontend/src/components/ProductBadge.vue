<script setup lang="ts">
/**
 * A tilted "sticker" with the product name, stuck onto the Xpro logo on dark
 * backgrounds. It floats gently and straightens on hover; all motion stops under
 * `prefers-reduced-motion`.
 */
const { label } = defineProps<{ label: string }>()
</script>

<template>
  <span class="product-badge">
    <span
      class="product-badge__dot"
      aria-hidden="true"
    />
    {{ label }}
  </span>
</template>

<style>
/* Registered, so the float animation and the hover can both transition them smoothly. */
@property --product-badge-tilt {
  syntax: '<angle>';
  inherits: false;
  initial-value: -8deg;
}

@property --product-badge-lift {
  syntax: '<length>';
  inherits: false;
  initial-value: 0px;
}

@property --product-badge-scale {
  syntax: '<number>';
  inherits: false;
  initial-value: 1;
}
</style>

<style scoped>
.product-badge {
  position: relative;
  display: inline-flex;
  align-items: center;
  gap: 8px;
  height: 32px;
  padding: 6px 14px;
  border: 1px solid transparent;
  border-radius: 999px;
  /* Two backgrounds: the fill inside the padding box, the gradient "glow" edge under the border. */
  background:
    linear-gradient(135deg, #1a1a1d, #232327) padding-box,
    linear-gradient(135deg, rgb(255 120 140 / 50%), rgb(255 255 255 / 15%)) border-box;
  box-shadow: 0 4px 12px rgb(0 0 0 / 40%);
  color: #fff;
  font-family: var(--font-display);
  font-size: 14px;
  font-weight: 600;
  line-height: 1;
  white-space: nowrap;
  /* `--product-badge-size` lets a layout shrink the sticker without touching the motion. */
  transform: translateY(var(--product-badge-lift)) rotate(var(--product-badge-tilt))
    scale(calc(var(--product-badge-size, 1) * var(--product-badge-scale)));
  transform-origin: left center;
  animation: product-badge-float 4s ease-in-out infinite alternate;
  transition:
    --product-badge-tilt 0.3s ease,
    --product-badge-lift 0.3s ease,
    --product-badge-scale 0.3s ease;
}

.product-badge:hover {
  --product-badge-tilt: 0deg;
  --product-badge-lift: 0px;
  --product-badge-scale: 1.05;

  animation: none;
}

.product-badge__dot {
  width: 6px;
  height: 6px;
  flex-shrink: 0;
  border-radius: 50%;
  background: #ff4d5e;
  box-shadow: 0 0 6px #ff4d5e;
  animation: product-badge-pulse 2s ease-in-out infinite;
}

@keyframes product-badge-float {
  from {
    --product-badge-tilt: -8deg;
    --product-badge-lift: 0px;
  }

  to {
    --product-badge-tilt: -5deg;
    --product-badge-lift: -2px;
  }
}

@keyframes product-badge-pulse {
  0%,
  100% {
    opacity: 1;
  }

  50% {
    opacity: 0.4;
  }
}

@media (prefers-reduced-motion: reduce) {
  .product-badge,
  .product-badge__dot {
    animation: none;
    transition: none;
  }
}
</style>
