<script setup lang="ts">
import { RouterView } from 'vue-router'

import BrandLockup from '@/components/BrandLockup.vue'
</script>

<template>
  <main class="auth-layout">
    <div class="auth-layout__column">
      <BrandLockup />
      <RouterView />
    </div>
  </main>
</template>

<style scoped>
.auth-layout {
  display: grid;
  place-items: center;
  min-height: 100%;
  padding: var(--space-4);
  background:
    radial-gradient(60vmax 45vmax at 0% 0%, var(--auth-glow-purple), transparent 70%),
    radial-gradient(55vmax 45vmax at 100% 100%, var(--auth-glow-blue), transparent 70%),
    radial-gradient(35vmax 30vmax at 85% 10%, var(--auth-glow-green), transparent 70%),
    var(--color-shell);
}

.auth-layout__column {
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: var(--space-5);
  width: 100%;
  max-width: 400px;
}
</style>
