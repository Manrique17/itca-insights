<script setup>
import { computed, ref } from 'vue'
import PageHeader from '@/components/PageHeader.vue'
import FilterBar from '@/components/FilterBar.vue'
import ChartPanel from '@/components/ChartPanel.vue'
import DataTable from '@/components/DataTable.vue'
import LoadingState from '@/components/LoadingState.vue'
import ErrorState from '@/components/ErrorState.vue'
import { fetchEnrollmentTrends } from '@/services/dashboardService'
import { useDashboardData } from '@/composables/useDashboardData'
import { useAuthStore } from '@/stores/auth'
import { useFiltersStore } from '@/stores/filters'
import { MODALITY_LABELS, SHIFT_LABELS, labelFor } from '@/utils/labels'

const auth = useAuthStore()
const filters = useFiltersStore()

const GROUPINGS = [
  { value: '', label: 'Sin desglose' },
  { value: 'career', label: 'Carrera' },
  { value: 'campus', label: 'Sede' },
  { value: 'modality', label: 'Modalidad' },
  { value: 'shift', label: 'Jornada' },
]

const groupBy = ref('')

const { data, loading, error, updatedAt, reload } = useDashboardData(
  ({ period, ...params }) => fetchEnrollmentTrends({ ...params, group_by: groupBy.value || undefined }),
  { sources: [groupBy], fallbackMessage: 'No se pudo cargar la matrícula.' },
)

const total = computed(() => data.value?.total ?? [])
const breakdown = computed(() => data.value?.breakdown ?? null)

const labels = computed(() => total.value.map((p) => p.period))

const seriesLabel = (series) => {
  if (breakdown.value?.dimension === 'modality') return labelFor(MODALITY_LABELS, series.code)
  if (breakdown.value?.dimension === 'shift') return labelFor(SHIFT_LABELS, series.code)
  return series.label
}

const trendDatasets = computed(() =>
  breakdown.value
    ? breakdown.value.series.map((series) => ({ label: seriesLabel(series), data: series.points.map((p) => p.enrollments) }))
    : [{ label: 'Matrículas', data: total.value.map((p) => p.enrollments), tone: 'retention' }],
)

const columns = [
  { key: 'period', label: 'Periodo', sortable: true },
  { key: 'enrollments', label: 'Matrículas', align: 'end', format: 'number', sortable: true },
  { key: 'variation_rate', label: 'Variación', align: 'end', format: 'signed-percent', sortable: true },
  { key: 'withdrawals', label: 'Retiros', align: 'end', format: 'number', sortable: true },
  { key: 'reinstatements', label: 'Reincorporaciones', align: 'end', format: 'number', sortable: true },
]
</script>

<template>
  <section class="page" aria-labelledby="page-title">
    <PageHeader
      title="Matrícula"
      description="Evolución de la matrícula por carrera, sede, modalidad y jornada."
      :updated-at="updatedAt"
    />

    <FilterBar
      v-model="filters.selection"
      :options="filters.options"
      :locked="auth.lockedFilters"
      :show-period="false"
    />

    <LoadingState v-if="loading && !total.length" label="Cargando matrícula" />
    <ErrorState v-else-if="error" :message="error" @retry="reload" />

    <div v-else class="page-body chart-grid" :class="{ 'is-refreshing': loading }" :aria-busy="loading ? 'true' : 'false'">
      <label class="inline-field span-2" for="group-by">
        Desglosar por
        <select id="group-by" v-model="groupBy">
          <option v-for="option in GROUPINGS" :key="option.value" :value="option.value">{{ option.label }}</option>
        </select>
      </label>
      <ChartPanel
        class="span-2"
        title="Matrícula por periodo"
        :description="breakdown ? 'Cada línea es un grupo del desglose seleccionado.' : 'Total de estudiantes matriculados en cada ciclo.'"
        type="line"
        :labels="labels"
        :datasets="trendDatasets"
        height="20rem"
      />
      <ChartPanel
        class="span-2"
        title="Variación frente al periodo anterior"
        description="Crecimiento (verde) o caída (rojo) de la matrícula de un ciclo al siguiente."
        type="bar"
        value-format="signed-percent"
        :labels="labels"
        :datasets="[{ label: 'Variación', data: total.map((p) => p.variation_rate), tone: 'retention', negativeTone: 'loss' }]"
      />
      <DataTable
        class="span-2"
        caption="Detalle por periodo"
        :columns="columns"
        :rows="total"
        row-key="period"
      />
    </div>
  </section>
</template>
