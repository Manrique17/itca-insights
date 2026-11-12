<script setup>
import { computed, onMounted, ref, watch } from 'vue'
import { useRouter } from 'vue-router'
import PageHeader from '@/components/PageHeader.vue'
import FilterBar from '@/components/FilterBar.vue'
import ChartPanel from '@/components/ChartPanel.vue'
import DataTable from '@/components/DataTable.vue'
import LoadingState from '@/components/LoadingState.vue'
import ErrorState from '@/components/ErrorState.vue'
import { fetchDropout } from '@/services/dashboardService'
import { useAuthStore } from '@/stores/auth'
import { useFiltersStore } from '@/stores/filters'
import { SHIFT_LABELS, labelFor } from '@/utils/labels'

const router = useRouter()
const auth = useAuthStore()
const filters = useFiltersStore()

const dropout = ref(null)
const updatedAt = ref('')
const loading = ref(true)
const error = ref('')

async function load() {
  loading.value = true
  error.value = ''
  try {
    await filters.ensureOptions()
    const { period, ...params } = filters.queryParams
    const response = await fetchDropout(params)
    dropout.value = response.data
    updatedAt.value = response.meta.data_updated_at
  } catch (e) {
    error.value = e.userMessage ?? 'No se pudo cargar la deserción.'
  } finally {
    loading.value = false
  }
}

onMounted(load)
watch(() => filters.queryParams, load, { deep: true })

const byPeriod = computed(() => dropout.value?.by_period ?? [])
const byShift = computed(() => dropout.value?.by_shift ?? [])
const byCareer = computed(() => dropout.value?.by_career ?? [])

function openCareer({ index }) {
  router.push({ name: 'career-detail', params: { code: byCareer.value[index].career } })
}

const cohortColumns = [
  { key: 'cohort', label: 'Cohorte', sortable: true },
  { key: 'cohort_size', label: 'Ingresaron', align: 'end', format: 'number', sortable: true },
  { key: 'dropouts', label: 'Desertaron', align: 'end', format: 'number', sortable: true },
  { key: 'graduates', label: 'Graduados', align: 'end', format: 'number', sortable: true },
  { key: 'active_students', label: 'Activos', align: 'end', format: 'number', sortable: true },
  { key: 'dropout_rate', label: 'Tasa de deserción', align: 'end', format: 'percent', sortable: true },
]
</script>

<template>
  <section class="page" aria-labelledby="page-title">
    <PageHeader
      title="Deserción"
      description="Qué ciclos, cohortes, jornadas y carreras pierden más estudiantes."
      :updated-at="updatedAt"
    />

    <FilterBar
      v-model="filters.selection"
      :options="filters.options"
      :locked="auth.lockedFilters"
      :show-period="false"
    />

    <LoadingState v-if="loading && !dropout" label="Cargando deserción" />
    <ErrorState v-else-if="error" :message="error" @retry="load" />

    <div v-else-if="dropout" class="page-body" :class="{ 'is-refreshing': loading }" :aria-busy="loading ? 'true' : 'false'">
      <div class="chart-grid">
        <ChartPanel
          class="span-2"
          title="Deserción por ciclo"
          description="Estudiantes cuyo último ciclo fue este y no regresaron, sobre la matrícula del ciclo. Los dos ciclos más recientes aún no se pueden determinar."
          type="bar"
          value-format="percent"
          :labels="byPeriod.map((p) => p.period)"
          :datasets="[{ label: 'Deserción', data: byPeriod.map((p) => p.dropout_rate), tone: 'loss' }]"
        />
        <ChartPanel
          title="Deserción por jornada"
          description="Porcentaje de estudiantes que ingresaron y desertaron."
          type="bar"
          horizontal
          value-format="percent"
          :labels="byShift.map((s) => labelFor(SHIFT_LABELS, s.shift))"
          :datasets="[{ label: 'Deserción', data: byShift.map((s) => s.dropout_rate), tone: 'loss' }]"
        />
        <ChartPanel
          title="Deserción por carrera"
          description="Selecciona una barra para abrir el detalle de la carrera."
          type="bar"
          horizontal
          clickable
          value-format="percent"
          :labels="byCareer.map((c) => c.label)"
          :datasets="[{ label: 'Deserción', data: byCareer.map((c) => c.dropout_rate), tone: 'loss' }]"
          @point-click="openCareer"
        />
      </div>

      <DataTable
        caption="Deserción por cohorte de ingreso"
        :columns="cohortColumns"
        :rows="dropout.by_cohort"
        row-key="cohort"
      />
    </div>
  </section>
</template>
