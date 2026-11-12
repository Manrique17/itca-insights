<script setup>
import { computed } from 'vue'
import {
  BarElement,
  CategoryScale,
  Chart as ChartJS,
  Filler,
  Legend,
  LinearScale,
  LineElement,
  PointElement,
  Tooltip,
} from 'chart.js'
import { Bar, Line } from 'vue-chartjs'
import { formatValue } from '@/utils/format'
import { FONT_FAMILY, GRID_COLOR, INK_MUTED, TONES, colorFor, wrapLabel } from '@/utils/chartTheme'

ChartJS.register(BarElement, CategoryScale, Filler, Legend, LinearScale, LineElement, PointElement, Tooltip)

const props = defineProps({
  title: { type: String, required: true },
  description: { type: String, default: '' },
  type: { type: String, default: 'line', validator: (v) => ['line', 'bar'].includes(v) },
  labels: { type: Array, required: true },
  datasets: { type: Array, required: true },
  horizontal: { type: Boolean, default: false },
  valueFormat: { type: String, default: 'number' },
  clickable: { type: Boolean, default: false },
  height: { type: String, default: '18rem' },
})

const emit = defineEmits(['point-click'])

const chartComponent = computed(() => (props.type === 'bar' ? Bar : Line))

const canvasHeight = computed(() =>
  props.horizontal
    ? `max(${props.height}, ${props.labels.length * Math.max(3, props.datasets.length * 2)}rem)`
    : props.height,
)

const chartData = computed(() => ({
  labels: props.horizontal ? props.labels.map((label) => wrapLabel(label)) : props.labels,
  datasets: props.datasets.map((dataset, index) => {
    const color = colorFor(dataset, index)
    // Bars below zero can take their own tone, e.g. an enrollment drop shown as a loss.
    const barColor = dataset.negativeTone
      ? dataset.data.map((value) => (value < 0 ? TONES[dataset.negativeTone] : color))
      : color
    return {
      label: dataset.label,
      data: dataset.data,
      borderColor: props.type === 'bar' ? barColor : color,
      backgroundColor: props.type === 'bar' ? barColor : `${color}1f`,
      borderWidth: 2,
      borderRadius: props.type === 'bar' ? 3 : 0,
      pointRadius: props.type === 'line' ? 3 : 0,
      pointHoverRadius: 6,
      tension: 0.25,
      fill: props.type === 'line' && props.datasets.length === 1,
      spanGaps: false,
    }
  }),
}))

const chartOptions = computed(() => {
  const valueAxis = {
    beginAtZero: true,
    grid: { color: GRID_COLOR },
    ticks: { color: INK_MUTED, callback: (value) => formatValue(value, props.valueFormat) },
  }
  // Horizontal charts show every category; their height grows with the number of bars instead.
  const categoryAxis = { grid: { display: false }, ticks: { color: INK_MUTED, autoSkip: !props.horizontal } }

  return {
    responsive: true,
    maintainAspectRatio: false,
    indexAxis: props.horizontal ? 'y' : 'x',
    interaction: { mode: 'nearest', intersect: props.type === 'bar' },
    font: { family: FONT_FAMILY },
    scales: props.horizontal ? { x: valueAxis, y: categoryAxis } : { x: categoryAxis, y: valueAxis },
    plugins: {
      legend: { display: props.datasets.length > 1, position: 'bottom', labels: { usePointStyle: true, boxWidth: 8 } },
      tooltip: {
        callbacks: {
          label: (context) => `${context.dataset.label}: ${formatValue(context.raw, props.valueFormat)}`,
        },
      },
    },
    onHover: (event, elements) => {
      if (props.clickable && event?.native?.target) {
        event.native.target.style.cursor = elements.length ? 'pointer' : 'default'
      }
    },
    onClick: (_event, elements) => {
      const [element] = elements
      if (!element) return
      emit('point-click', {
        index: element.index,
        label: props.labels[element.index],
        datasetIndex: element.datasetIndex,
        value: props.datasets[element.datasetIndex].data[element.index],
      })
    },
  }
})
</script>

<template>
  <figure class="chart-panel">
    <figcaption>
      <span class="chart-title">{{ title }}</span>
      <span v-if="description" class="chart-description">{{ description }}</span>
    </figcaption>
    <div class="chart-canvas" :style="{ height: canvasHeight }" role="img" :aria-label="`${title}. Los datos están en la tabla siguiente.`">
      <component :is="chartComponent" :data="chartData" :options="chartOptions" />
    </div>
    <details class="chart-data">
      <summary>Ver datos en tabla</summary>
      <table>
        <thead>
          <tr>
            <th scope="col">Categoría</th>
            <th v-for="dataset in datasets" :key="dataset.label" scope="col">{{ dataset.label }}</th>
          </tr>
        </thead>
        <tbody>
          <tr v-for="(label, index) in labels" :key="label">
            <th scope="row">{{ label }}</th>
            <td v-for="dataset in datasets" :key="dataset.label">{{ formatValue(dataset.data[index], valueFormat) }}</td>
          </tr>
        </tbody>
      </table>
    </details>
  </figure>
</template>

<style scoped>
.chart-panel {
  display: grid;
  gap: var(--space-3);
  margin: 0;
  padding: var(--space-4);
  background: var(--color-surface);
  border: 1px solid var(--color-rule);
  border-radius: var(--radius-md);
  min-width: 0;
}

figcaption {
  display: grid;
  gap: var(--space-1);
}

.chart-title {
  font-weight: 650;
}

.chart-description {
  font-size: var(--text-sm);
  color: var(--color-ink-muted);
  max-width: 70ch;
}

.chart-canvas {
  position: relative;
  min-height: 12rem;
}

.chart-data summary {
  font-size: var(--text-sm);
  color: var(--color-ink-muted);
  cursor: pointer;
}

.chart-data table {
  margin-top: var(--space-2);
  width: 100%;
  border-collapse: collapse;
  font-size: var(--text-sm);
}

.chart-data th,
.chart-data td {
  padding: var(--space-1) var(--space-2);
  border-bottom: 1px solid var(--color-rule);
  text-align: right;
}

.chart-data th[scope='row'],
.chart-data thead th:first-child {
  text-align: left;
}
</style>
