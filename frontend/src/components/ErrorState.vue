<script setup>
defineProps({
  message: { type: String, required: true },
  retryLabel: { type: String, default: 'Intentar de nuevo' },
})

defineEmits(['retry'])
</script>

<template>
  <div class="error-state" role="alert">
    <p class="message">{{ message }}</p>
    <button type="button" class="retry" @click="$emit('retry')">{{ retryLabel }}</button>
  </div>
</template>

<style scoped>
.error-state {
  display: grid;
  justify-items: start;
  gap: var(--space-3);
  padding: var(--space-4);
  border: 1px solid var(--color-loss);
  border-left-width: 4px;
  border-radius: var(--radius-sm);
  background: var(--color-loss-soft);
}

.message {
  color: var(--color-loss);
  font-weight: 600;
}

.retry {
  min-height: 2.5rem;
  padding: var(--space-2) var(--space-4);
  border: 1px solid var(--color-loss);
  border-radius: var(--radius-sm);
  background: var(--color-surface);
  color: var(--color-loss);
  font-weight: 600;
  cursor: pointer;
}
</style>
