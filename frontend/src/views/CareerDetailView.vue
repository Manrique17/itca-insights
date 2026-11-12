<script setup>
import { computed, onMounted, ref, watch } from 'vue'
import PageHeader from '@/components/PageHeader.vue'
import FilterBar from '@/components/FilterBar.vue'
import IndicatorCard from '@/components/IndicatorCard.vue'
import ChartPanel from '@/components/ChartPanel.vue'
import DataTable from '@/components/DataTable.vue'
import LoadingState from '@/components/LoadingState.vue'
import ErrorState from '@/components/ErrorState.vue'
import { fetchCareer } from '@/services/dashboardService'
import { useAuthStore } from '@/stores/auth'
import { useFiltersStore } from '@/stores/filters'

const props = defineProps({
  code: { type: String, required: true },
})

const auth = useAuthStore()
const filters = useFiltersStore()

const detail = ref(null)
const updatedAt = ref('')
const loading = ref(true)
const error = ref('')

async function load() {
  loading.value = true
  error.value = ''
  try {
    await filters.ensureOptions()
    const { career, ...params } = filters.queryParams
    const response = await fetchCareer(props.code, params)
    detail.value = response.data
    updatedAt.value = response.meta.data_updated_at
  } catch (e) {
    detail.value = null
    error.value = e.userMessage ?? 'No se pudo cargar la carrera.'
  } finally {
    loading.value = false
  }
}

onMounted(load)
watch([() => props.code, () => filters.queryParams], load, { deep: true })

const career = computed(() => detail.value?.career)
const summary = computed(() => detail.value?.summary)
const levelLabel = computed(() =>
  career.value?.level === 'engineering' ? `Ingeniería, ${career.value.duration_cycles} ciclos` : `Técnico, ${career.value?.duration_cycles} ciclos`,
)

const hardestModules = computed(() =>
  [...(detail.value?.modules ?? [])]
    .filter((m) => m.failure_rate !== null)
    .sort((a, b) => b.failure_rate - a.failure_rate)
    .slice(0, 8),
)

const moduleColumns = [
  { key: 'curriculum_cycle', label: 'Ciclo', align: 'end', sortable: true },
  { key: 'name', label: 'Materia', sortable: true },
  { key: 'graded', label: 'Calificados', align: 'end', format: 'number', sortable: true },
  { key: 'failure_rate', label: 'Reprobación', align: 'end', format: 'percent', sortable: true },
  { key: 'avg_grade', label: 'Promedio', align: 'end', format: 'decimal', sortable: true },
]

const cohortColumns = [
  { key: 'cohort', label: 'Cohorte', sortable: true },
  { key: 'cohort_size', label: 'Ingresaron', align: 'end', format: 'number', sortable: true },
  { key: 'dropouts', label: 'Desertaron', align: 'end', format: 'number', sortable: true },
  { key: 'graduates', label: 'Graduados', align: 'end', format: 'number', sortable: true },
  { key: 'dropout_rate', label: 'Deserción', align: 'end', format: 'percent', sortable: true },
]
</script>

<template>
  <section class="page" aria-labelledby="page-title">
    <PageHeader
      :title="career?.name ?? `Carrera ${code}`"
      :description="career ? levelLabel : ''"
      :updated-at="updatedAt"
    >
      <RouterLink class="back" :to="{ name: 'dropout' }">Volver a deserción</RouterLink>
    </PageHeader>

    <FilterBar
      v-model="filters.selection"
      :options="filters.options"
      :locked="auth.lockedFilters"
      :fields="['campus', 'modality', 'shift']"
    />

    <LoadingState v-if="loading && !detail" label="Cargando carrera" :blocks="4" />
    <ErrorState v-else-if="error" :message="error" @retry="load" />

    <div v-else-if="detail" class="page-body" :class="{ 'is-refreshing': loading }" :aria-busy="loading ? 'true' : 'false'">
      <div class="ledger">
        <IndicatorCard
          label="Matrícula del periodo"
          :value="summary.enrollments"
          :delta="summary.enrollment_variation_rate"
          increase-is="good"
          tone="retention"
        />
        <IndicatorCard
          label="Reprobación del periodo"
          :value="summary.failure_rate"
          format="percent"
          unavailable-reason="Sin calificaciones todavía."
        />
        <IndicatorCard label="Activos en riesgo alto" :value="detail.risk.high" tone="loss" />
        <IndicatorCard label="Riesgo medio" :value="detail.risk.medium" tone="warning" />
        <IndicatorCard label="Cuellos de botella" :value="summary.bottleneck_modules" />
      </div>

      <div class="chart-grid">
        <ChartPanel
          title="Matrícula por periodo"
          type="line"
          :labels="detail.trend.map((p) => p.period)"
          :datasets="[{ label: 'Matrículas', data: detail.trend.map((p) => p.enrollments), tone: 'retention' }]"
        />
        <ChartPanel
          title="Materias con más reprobación"
          description="Las ocho materias con mayor porcentaje de reprobados en todos los periodos."
          type="bar"
          horizontal
          value-format="percent"
          :labels="hardestModules.map((m) => m.name)"
          :datasets="[{ label: 'Reprobación', data: hardestModules.map((m) => m.failure_rate), tone: 'warning' }]"
        />
      </div>

      <DataTable caption="Materias del plan de estudios (reprobación histórica)" :columns="moduleColumns" :rows="detail.modules" row-key="code">
        <template #cell-name="{ row }">
          {{ row.name }}
          <span v-if="row.is_bottleneck" class="badge" :class="row.severity === 'high' ? 'badge-loss' : 'badge-warning'">
            Cuello de botella
          </span>
        </template>
      </DataTable>

      <DataTable caption="Cohortes de ingreso" :columns="cohortColumns" :rows="detail.cohorts" row-key="cohort" />
    </div>
  </section>
</template>

<style scoped>
.back {
  font-size: var(--text-sm);
  font-weight: 600;
  text-underline-offset: 3px;
}
</style>
