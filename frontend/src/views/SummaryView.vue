<script setup>
import { computed, onMounted, ref, watch } from 'vue'
import { useRouter } from 'vue-router'
import PageHeader from '@/components/PageHeader.vue'
import FilterBar from '@/components/FilterBar.vue'
import IndicatorCard from '@/components/IndicatorCard.vue'
import ChartPanel from '@/components/ChartPanel.vue'
import AlertCard from '@/components/AlertCard.vue'
import LoadingState from '@/components/LoadingState.vue'
import ErrorState from '@/components/ErrorState.vue'
import { fetchDropout, fetchEnrollmentTrends, fetchSummary } from '@/services/dashboardService'
import { useAuthStore } from '@/stores/auth'
import { useFiltersStore } from '@/stores/filters'

const router = useRouter()
const auth = useAuthStore()
const filters = useFiltersStore()

const summary = ref(null)
const trend = ref([])
const dropoutByCareer = ref([])
const updatedAt = ref('')
const loading = ref(true)
const error = ref('')

async function load() {
  loading.value = true
  error.value = ''
  try {
    await filters.ensureOptions()
    const { period, ...history } = filters.queryParams
    const [summaryResponse, trendResponse, dropoutResponse] = await Promise.all([
      fetchSummary(filters.queryParams),
      fetchEnrollmentTrends(history),
      fetchDropout(history),
    ])
    summary.value = summaryResponse.data
    trend.value = trendResponse.data.total
    dropoutByCareer.value = dropoutResponse.data.by_career
    updatedAt.value = summaryResponse.meta.data_updated_at
  } catch (e) {
    error.value = e.userMessage ?? 'No se pudo cargar el resumen.'
  } finally {
    loading.value = false
  }
}

onMounted(load)
watch(() => filters.queryParams, load, { deep: true })

const period = computed(() => summary.value?.period)
const previousLabel = computed(() => {
  const periods = filters.options.periods
  const index = periods.findIndex((p) => p.code === period.value?.code)
  return index > 0 ? `vs. ${periods[index - 1].code}` : ''
})

const dropoutReason = computed(() =>
  period.value?.is_in_progress
    ? 'El ciclo está en curso.'
    : 'Se confirma tras dos ciclos sin matrícula.',
)

function openCareer({ index }) {
  router.push({ name: 'career-detail', params: { code: dropoutByCareer.value[index].career } })
}
</script>

<template>
  <section class="page" aria-labelledby="page-title">
    <PageHeader
      title="Resumen general"
      description="Matrícula, deserción y rendimiento del periodo seleccionado."
      :updated-at="updatedAt"
    />

    <FilterBar v-model="filters.selection" :options="filters.options" :locked="auth.lockedFilters" />

    <LoadingState v-if="loading && !summary" label="Cargando resumen" :blocks="4" />
    <ErrorState v-else-if="error" :message="error" @retry="load" />

    <div v-else-if="summary" class="page-body" :class="{ 'is-refreshing': loading }" :aria-busy="loading ? 'true' : 'false'">
      <section class="page-section" aria-labelledby="kpi-title">
        <h2 id="kpi-title">Periodo {{ period.code }}{{ period.is_in_progress ? ' (en curso)' : '' }}</h2>
        <div class="ledger">
          <IndicatorCard
            label="Matrícula"
            :value="summary.enrollments"
            :delta="summary.enrollment_variation_rate"
            :delta-label="previousLabel"
            increase-is="good"
            tone="retention"
          />
          <IndicatorCard
            label="Deserción del periodo"
            :value="summary.dropout_rate"
            format="percent"
            tone="loss"
            :unavailable-reason="dropoutReason"
            :hint="summary.dropouts !== null ? `${summary.dropouts} estudiantes` : ''"
          />
          <IndicatorCard
            label="Reprobación"
            :value="summary.failure_rate"
            format="percent"
            unavailable-reason="Sin calificaciones todavía."
          />
          <IndicatorCard
            label="Promedio"
            :value="summary.avg_grade"
            format="decimal"
            unavailable-reason="Sin calificaciones todavía."
          />
          <IndicatorCard label="Retiros" :value="summary.withdrawals" hint="Durante el ciclo" />
          <IndicatorCard label="Reincorporaciones" :value="summary.reinstatements" hint="Regresaron tras ausentarse" />
        </div>
      </section>

      <section class="page-section" aria-labelledby="attention-title">
        <h2 id="attention-title">Requiere atención</h2>
        <div class="card-grid">
          <AlertCard
            severity="high"
            :title="`${summary.high_risk_active_students} estudiantes activos en riesgo alto`"
            action-label="Ver alertas y reglas"
            action-to="/alertas"
          >
            <p>Clasificados por reglas de minería de datos a partir de su historial académico.</p>
          </AlertCard>
          <AlertCard
            severity="medium"
            :title="`${summary.bottleneck_modules} materias cuello de botella`"
            action-label="Ver materias"
            action-to="/alertas"
          >
            <p>Alta reprobación y mayor deserción entre quienes las reprueban.</p>
          </AlertCard>
        </div>
      </section>

      <div class="chart-grid">
        <ChartPanel
          title="Matrícula por periodo"
          description="Estudiantes matriculados en cada ciclo."
          type="line"
          :labels="trend.map((p) => p.period)"
          :datasets="[{ label: 'Matrículas', data: trend.map((p) => p.enrollments), tone: 'retention' }]"
        />
        <ChartPanel
          title="Deserción por carrera"
          description="Porcentaje de estudiantes de todas las cohortes que desertaron. Selecciona una barra para ver la carrera."
          type="bar"
          horizontal
          clickable
          value-format="percent"
          :labels="dropoutByCareer.map((c) => c.label)"
          :datasets="[{ label: 'Deserción', data: dropoutByCareer.map((c) => c.dropout_rate), tone: 'loss' }]"
          @point-click="openCareer"
        />
      </div>
    </div>
  </section>
</template>
