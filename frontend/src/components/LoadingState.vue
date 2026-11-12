<script setup>
defineProps({
  label: { type: String, default: 'Cargando datos' },
  blocks: { type: Number, default: 3 },
})
</script>

<template>
  <div class="loading" aria-busy="true" aria-live="polite">
    <span class="visually-hidden">{{ label }}…</span>
    <div v-for="n in blocks" :key="n" class="skeleton" aria-hidden="true"></div>
  </div>
</template>

<style scoped>
.loading {
  display: grid;
  gap: var(--space-3);
}

/* The shimmer tells the user data is on its way and where it will appear. */
.skeleton {
  height: 5rem;
  border-radius: var(--radius-md);
  background: linear-gradient(90deg, var(--color-rule) 0%, #e8ecea 40%, var(--color-rule) 80%);
  background-size: 200% 100%;
  animation: shimmer 1.4s linear infinite;
}

.skeleton:first-child {
  height: 3rem;
}

@keyframes shimmer {
  from {
    background-position: 100% 0;
  }
  to {
    background-position: -100% 0;
  }
}

@media (prefers-reduced-motion: reduce) {
  .skeleton {
    animation: none;
  }
}
</style>
