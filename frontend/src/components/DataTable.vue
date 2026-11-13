<script setup>
import { computed, ref } from 'vue'
import { formatValue } from '@/utils/format'

const props = defineProps({
  columns: { type: Array, required: true },
  rows: { type: Array, required: true },
  rowKey: { type: String, required: true },
  caption: { type: String, required: true },
  captionHidden: { type: Boolean, default: false },
  initialSort: { type: Object, default: null },
  emptyMessage: { type: String, default: 'No hay datos para esta selección.' },
})

const emit = defineEmits(['row-click'])

const sort = ref(props.initialSort ? { ...props.initialSort } : null)
const collator = new Intl.Collator('es', { sensitivity: 'base', numeric: true })

const sortedRows = computed(() => {
  if (!sort.value) return props.rows
  const { key, direction } = sort.value
  const factor = direction === 'ascending' ? 1 : -1
  return [...props.rows].sort((a, b) => {
    const left = a[key]
    const right = b[key]
    if (left === right) return 0
    if (left === null || left === undefined) return 1
    if (right === null || right === undefined) return -1
    const result = typeof left === 'number' ? left - right : collator.compare(String(left), String(right))
    return result * factor
  })
})

// Numbers start descending (largest first), text starts ascending.
function toggleSort(column) {
  if (sort.value?.key === column.key) {
    sort.value.direction = sort.value.direction === 'ascending' ? 'descending' : 'ascending'
    return
  }
  const numeric = props.rows.some((row) => typeof row[column.key] === 'number')
  sort.value = { key: column.key, direction: numeric ? 'descending' : 'ascending' }
}

function ariaSort(column) {
  if (!column.sortable) return undefined
  return sort.value?.key === column.key ? sort.value.direction : 'none'
}

const display = (row, column) => (column.format ? formatValue(row[column.key], column.format) : row[column.key])
</script>

<template>
  <div class="table-region" role="region" :aria-label="caption" tabindex="0">
    <table>
      <caption :class="{ 'visually-hidden': captionHidden }">{{ caption }}</caption>
      <thead>
        <tr>
          <th
            v-for="column in columns"
            :key="column.key"
            scope="col"
            :class="`align-${column.align ?? 'start'}`"
            :aria-sort="ariaSort(column)"
          >
            <button v-if="column.sortable" type="button" class="sort" @click="toggleSort(column)">
              {{ column.label }}
              <span class="sort-icon" aria-hidden="true">
                {{ sort?.key === column.key ? (sort.direction === 'ascending' ? '▲' : '▼') : '↕' }}
              </span>
            </button>
            <template v-else>{{ column.label }}</template>
          </th>
        </tr>
      </thead>
      <tbody>
        <tr v-if="!sortedRows.length">
          <td :colspan="columns.length" class="empty">{{ emptyMessage }}</td>
        </tr>
        <tr v-for="row in sortedRows" :key="row[rowKey]" @click="emit('row-click', row)">
          <td v-for="column in columns" :key="column.key" :class="`align-${column.align ?? 'start'}`">
            <slot :name="`cell-${column.key}`" :row="row" :value="row[column.key]">
              {{ display(row, column) }}
            </slot>
          </td>
        </tr>
      </tbody>
    </table>
  </div>
</template>

<style scoped>
.table-region {
  overflow-x: auto;
  background: var(--color-surface);
  border: 1px solid var(--color-rule);
  border-radius: var(--radius-md);
}

table {
  width: 100%;
  border-collapse: collapse;
  font-size: var(--text-sm);
}

caption {
  padding: var(--space-3) var(--space-4);
  text-align: left;
  font-weight: 650;
  font-size: var(--text-base);
}

th,
td {
  padding: var(--space-2) var(--space-4);
  border-bottom: 1px solid var(--color-rule);
  white-space: nowrap;
}

th {
  font-weight: 600;
  color: var(--color-ink-muted);
  background: var(--color-paper);
}

tbody tr:hover {
  background: var(--color-paper);
}

tbody tr:last-child td {
  border-bottom: 0;
}

.align-start {
  text-align: left;
}

.align-end {
  text-align: right;
}

.sort {
  display: inline-flex;
  align-items: center;
  gap: var(--space-1);
  padding: 0;
  border: 0;
  background: none;
  font-weight: inherit;
  color: inherit;
  cursor: pointer;
}

.sort-icon {
  font-size: var(--text-xs);
}

.empty {
  padding: var(--space-5);
  text-align: center;
  color: var(--color-ink-muted);
  white-space: normal;
}
</style>
