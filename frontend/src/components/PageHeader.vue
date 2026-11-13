<script setup>
import { computed } from 'vue'
import { formatDateTime } from '@/utils/format'

const props = defineProps({
  title: { type: String, required: true },
  description: { type: String, default: '' },
  updatedAt: { type: String, default: '' },
})

const updated = computed(() => formatDateTime(props.updatedAt))
</script>

<template>
  <header class="page-header">
    <div class="titles">
      <h1 id="page-title">{{ title }}</h1>
      <p v-if="description" class="description">{{ description }}</p>
    </div>
    <p v-if="updated" class="updated">Datos actualizados el {{ updated }}</p>
    <slot />
  </header>
</template>

<style scoped>
.page-header {
  display: flex;
  flex-wrap: wrap;
  align-items: flex-end;
  justify-content: space-between;
  gap: var(--space-2) var(--space-5);
}

.titles {
  display: grid;
  gap: var(--space-2);
}

.description {
  color: var(--color-ink-muted);
}

.updated {
  font-size: var(--text-sm);
  color: var(--color-ink-muted);
}
</style>
