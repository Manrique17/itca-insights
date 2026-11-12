<script setup>
import { computed } from 'vue'
import { formatValue } from '@/utils/format'

const props = defineProps({
  label: { type: String, required: true },
  value: { type: Number, default: null },
  format: { type: String, default: 'number' },
  tone: { type: String, default: 'neutral' },
  delta: { type: Number, default: null },
  deltaLabel: { type: String, default: '' },
  // Whether an increase is good news ("good") or bad news ("bad") for this indicator.
  increaseIs: { type: String, default: 'good' },
  unavailableReason: { type: String, default: '' },
  hint: { type: String, default: '' },
})

const formattedValue = computed(() => formatValue(props.value, props.format))

const deltaClass = computed(() => {
  if (props.delta === null || props.delta === 0) return 'is-flat'
  const rising = props.delta > 0
  return rising === (props.increaseIs === 'good') ? 'is-good' : 'is-bad'
})

const deltaArrow = computed(() => (props.delta > 0 ? '▲' : props.delta < 0 ? '▼' : '■'))
</script>

<template>
  <article class="indicator" :class="`tone-${tone}`">
    <h3 class="label">{{ label }}</h3>
    <p class="value">{{ formattedValue }}</p>
    <p v-if="value === null && unavailableReason" class="note">{{ unavailableReason }}</p>
    <p v-else-if="delta !== null" class="delta" :class="deltaClass">
      <span aria-hidden="true">{{ deltaArrow }}</span>
      {{ formatValue(delta, 'signed-percent') }}
      <span class="delta-label">{{ deltaLabel }}</span>
    </p>
    <p v-else-if="hint" class="note">{{ hint }}</p>
  </article>
</template>

<style scoped>
.indicator {
  display: grid;
  align-content: start;
  gap: var(--space-1);
  padding: var(--space-4);
  min-width: 0;
}

.label {
  font-size: var(--text-sm);
  font-weight: 500;
  color: var(--color-ink-muted);
}

.value {
  font-size: var(--text-xl);
  font-weight: 700;
  line-height: 1.1;
  letter-spacing: -0.01em;
}

.tone-loss .value {
  color: var(--color-loss);
}

.tone-warning .value {
  color: var(--color-warning-ink);
}

.tone-retention .value {
  color: var(--color-retention);
}

.delta,
.note {
  font-size: var(--text-sm);
  color: var(--color-ink-muted);
}

.delta {
  display: flex;
  flex-wrap: wrap;
  align-items: baseline;
  gap: var(--space-1);
  font-weight: 600;
}

.delta.is-good {
  color: var(--color-retention);
}

.delta.is-bad {
  color: var(--color-loss);
}

.delta-label {
  font-weight: 400;
  color: var(--color-ink-muted);
}
</style>
