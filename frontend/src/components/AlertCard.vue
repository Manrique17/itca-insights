<script setup>
import { SEVERITY_LABELS } from '@/utils/labels'

defineProps({
  severity: { type: String, default: 'medium', validator: (v) => ['high', 'medium', 'info'].includes(v) },
  title: { type: String, required: true },
  subtitle: { type: String, default: '' },
  actionLabel: { type: String, default: '' },
  actionTo: { type: [String, Object], default: null },
})
</script>

<template>
  <article class="alert" :class="`is-${severity}`">
    <header class="alert-header">
      <p class="severity">{{ SEVERITY_LABELS[severity] }}</p>
      <h3>{{ title }}</h3>
      <p v-if="subtitle" class="subtitle">{{ subtitle }}</p>
    </header>
    <div class="alert-body">
      <slot />
    </div>
    <RouterLink v-if="actionTo && actionLabel" :to="actionTo" class="action">{{ actionLabel }}</RouterLink>
  </article>
</template>

<style scoped>
.alert {
  display: grid;
  gap: var(--space-3);
  padding: var(--space-4);
  background: var(--color-surface);
  border: 1px solid var(--color-rule);
  border-left-width: 4px;
  border-radius: var(--radius-sm);
}

.alert.is-high {
  border-left-color: var(--color-loss);
}

.alert.is-medium {
  border-left-color: var(--color-warning);
}

.alert.is-info {
  border-left-color: var(--color-retention);
}

.alert-header {
  display: grid;
  gap: var(--space-1);
}

.severity {
  justify-self: start;
  padding: 0 var(--space-2);
  border-radius: var(--radius-sm);
  font-size: var(--text-xs);
  font-weight: 650;
}

.is-high .severity {
  background: var(--color-loss-soft);
  color: var(--color-loss);
}

.is-medium .severity {
  background: var(--color-warning-soft);
  color: var(--color-warning-ink);
}

.is-info .severity {
  background: var(--color-retention-soft);
  color: var(--color-retention);
}

.subtitle {
  color: var(--color-ink-muted);
  font-size: var(--text-sm);
}

.alert-body {
  font-size: var(--text-sm);
}

.action {
  justify-self: start;
  font-weight: 600;
  font-size: var(--text-sm);
  color: var(--color-ink);
  text-underline-offset: 3px;
}
</style>
