<script setup>
import { computed, nextTick, onMounted, ref, watch } from 'vue'
import { MODALITY_LABELS, SHIFT_LABELS, labelFor } from '@/utils/labels'

const props = defineProps({
  modelValue: { type: Object, required: true },
  options: { type: Object, required: true },
  showPeriod: { type: Boolean, default: true },
  fields: { type: Array, default: () => ['career', 'campus', 'modality', 'shift'] },
  locked: { type: Array, default: () => [] },
})

const emit = defineEmits(['update:modelValue'])

const FIELD_CONFIG = {
  career: { label: 'Carrera', all: 'Todas las carreras' },
  campus: { label: 'Sede', all: 'Todas las sedes' },
  modality: { label: 'Modalidad', all: 'Todas las modalidades' },
  shift: { label: 'Jornada', all: 'Todas las jornadas' },
}

const choices = computed(() => ({
  career: props.options.careers.map((c) => ({ value: c.code, label: c.name })),
  campus: props.options.campuses.map((c) => ({ value: c.code, label: c.name })),
  modality: props.options.modalities.map((m) => ({ value: m, label: labelFor(MODALITY_LABELS, m) })),
  shift: props.options.shifts.map((s) => ({ value: s, label: labelFor(SHIFT_LABELS, s) })),
}))

const years = computed(() => {
  const grouped = new Map()
  for (const period of props.options.periods) {
    if (!grouped.has(period.year)) grouped.set(period.year, [])
    grouped.get(period.year).push(period)
  }
  return [...grouped.entries()].map(([year, cycles]) => ({ year, cycles }))
})

function update(key, value) {
  emit('update:modelValue', { ...props.modelValue, [key]: value || null })
}

const isLocked = (key) => props.locked.includes(key)

// On narrow screens the ruler scrolls; keep the selected cycle in view (the latest one by default).
const track = ref(null)

async function revealSelected() {
  await nextTick()
  const selected = track.value?.querySelector('.is-selected')
  if (!selected) return
  const { offsetLeft, offsetWidth } = selected
  track.value.scrollLeft = offsetLeft - (track.value.clientWidth - offsetWidth) / 2
}

onMounted(revealSelected)
watch(() => [props.modelValue.period, props.options.periods.length], revealSelected)
</script>

<template>
  <div class="filter-bar">
    <fieldset v-if="showPeriod" class="ruler">
      <legend>Periodo</legend>
      <div ref="track" class="ruler-track">
        <div v-for="group in years" :key="group.year" class="ruler-year">
          <span class="ruler-year-label" aria-hidden="true">{{ group.year }}</span>
          <div class="ruler-cycles">
            <label
              v-for="period in group.cycles"
              :key="period.code"
              class="ruler-cycle"
              :data-period="period.code"
              :class="{
                'is-selected': modelValue.period === period.code,
                'is-in-progress': period.is_in_progress,
                'is-undetermined': !period.dropout_determinable,
              }"
            >
              <input
                type="radio"
                name="period"
                class="visually-hidden"
                :value="period.code"
                :checked="modelValue.period === period.code"
                @change="update('period', period.code)"
              />
              <span class="visually-hidden">{{ period.code }}</span>
              <span aria-hidden="true">{{ period.cycle_number === 1 ? 'I' : 'II' }}</span>
              <span v-if="period.is_in_progress" class="visually-hidden">(en curso)</span>
            </label>
          </div>
        </div>
      </div>
      <p class="ruler-legend">
        <span class="mark mark-progress" aria-hidden="true"></span> En curso
        <span class="mark mark-undetermined" aria-hidden="true"></span> Deserción aún no determinable
      </p>
    </fieldset>

    <div class="selects">
      <div v-for="key in fields" :key="key" class="field">
        <label :for="`filter-${key}`">{{ FIELD_CONFIG[key].label }}</label>
        <select
          :id="`filter-${key}`"
          :value="modelValue[key] ?? ''"
          :disabled="isLocked(key)"
          @change="update(key, $event.target.value)"
        >
          <option v-if="!isLocked(key)" value="">{{ FIELD_CONFIG[key].all }}</option>
          <option v-for="choice in choices[key]" :key="choice.value" :value="choice.value">
            {{ choice.label }}
          </option>
        </select>
      </div>
    </div>
  </div>
</template>

<style scoped>
.filter-bar {
  display: grid;
  gap: var(--space-4);
  padding: var(--space-4);
  background: var(--color-surface);
  border: 1px solid var(--color-rule);
  border-radius: var(--radius-md);
}

.ruler {
  margin: 0;
  padding: 0;
  border: 0;
  min-width: 0;
}

.ruler legend {
  font-weight: 600;
  font-size: var(--text-sm);
  margin-bottom: var(--space-2);
}

.ruler-track {
  position: relative;
  display: flex;
  overflow-x: auto;
  scrollbar-width: thin;
  border-bottom: 2px solid var(--color-ink);
}

.ruler-year {
  flex: 1 0 auto;
  display: grid;
  border-left: 1px solid var(--color-rule-strong);
}

.ruler-year:first-child {
  border-left: 0;
}

.ruler-year-label {
  padding: 0 var(--space-2);
  font-size: var(--text-xs);
  color: var(--color-ink-muted);
}

.ruler-cycles {
  display: flex;
}

.ruler-cycle {
  position: relative;
  flex: 1 0 2.75rem;
  display: grid;
  place-items: center;
  min-height: 2.75rem;
  font-weight: 600;
  color: var(--color-ink-muted);
  cursor: pointer;
  transition: color var(--duration-fast), background-color var(--duration-fast);
}

.ruler-cycle::after {
  content: '';
  position: absolute;
  inset: auto 0 -2px;
  height: 4px;
  background: transparent;
  transition: background-color var(--duration-base) var(--ease-out);
}

.ruler-cycle:hover {
  color: var(--color-ink);
  background: var(--color-paper);
}

.ruler-cycle.is-undetermined {
  background-image: repeating-linear-gradient(
    135deg,
    transparent 0 6px,
    rgba(201, 146, 43, 0.14) 6px 9px
  );
}

.ruler-cycle.is-in-progress::before {
  content: '';
  position: absolute;
  top: 6px;
  right: 6px;
  width: 6px;
  height: 6px;
  border-radius: 50%;
  background: var(--color-warning);
}

.ruler-cycle.is-selected {
  color: var(--color-surface);
  background-color: var(--color-ink);
}

.ruler-cycle.is-selected::after {
  background: var(--color-brand);
}

.ruler-cycle:has(input:focus-visible) {
  outline: 3px solid var(--color-focus);
  outline-offset: -3px;
}

.ruler-legend {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: var(--space-2) var(--space-3);
  margin-top: var(--space-2);
  font-size: var(--text-xs);
  color: var(--color-ink-muted);
}

.mark {
  display: inline-block;
  width: 0.75rem;
  height: 0.75rem;
  margin-right: calc(-1 * var(--space-2));
}

.mark-progress {
  border-radius: 50%;
  background: var(--color-warning);
  transform: scale(0.6);
}

.mark-undetermined {
  border: 1px solid var(--color-rule-strong);
  background-image: repeating-linear-gradient(135deg, transparent 0 3px, rgba(201, 146, 43, 0.35) 3px 5px);
}

.selects {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(12rem, 1fr));
  gap: var(--space-3);
}

.field {
  display: grid;
  gap: var(--space-1);
  min-width: 0;
}

.field label {
  font-size: var(--text-sm);
  font-weight: 600;
}

select {
  width: 100%;
  min-width: 0;
  min-height: 2.75rem;
  padding: var(--space-2) var(--space-3);
  border: 1px solid var(--color-rule-strong);
  border-radius: var(--radius-sm);
  background: var(--color-surface);
}

select:disabled {
  background: var(--color-paper);
  color: var(--color-ink-muted);
}
</style>
