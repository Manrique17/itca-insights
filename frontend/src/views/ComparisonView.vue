<script setup>
import { computed, onMounted, ref, watch } from 'vue'
import { useRouter } from 'vue-router'
import PageHeader from '@/components/PageHeader.vue'
import FilterBar from '@/components/FilterBar.vue'
import ChartPanel from '@/components/ChartPanel.vue'
import DataTable from '@/components/DataTable.vue'
import LoadingState from '@/components/LoadingState.vue'
import ErrorState from '@/components/ErrorState.vue'
import { fetchComparison } from '@/services/dashboardService'
import { useFiltersStore } from '@/stores/filters'

const router = useRouter()
const filters = useFiltersStore()

const comparison = ref(null)
const updatedAt = ref('')
const loading = ref(true)
const error = ref('')

async function load() {
  loading.value = true
  error.value = ''
  try {
    await filters.ensureOptions()
    const { career, campus, ...params } = filters.queryParams
    const response = await fetchComparison(params)
    comparison.value = response.data
    updatedAt.value = response.meta.data_updated_at
  } catch (e) {
    error.value = e.userMessage ?? 'No se pudo cargar la comparativa.'
  } finally {
    loading.value = false
  }
}

onMounted(load)
watch(() => filters.queryParams, load, { deep: true })

const careers = computed(() => comparison.value?.careers ?? [])
const campuses = computed(() => comparison.value?.campuses ?? [])

function openCareer({ index }) {
  router.push({ name: 'career-detail', params: { code: careers.value[index].career } })
}

const columns = (key, label) => [
  { key: 'label', label, sortable: true },
  { key: 'enrollments', label: 'Matrícula', align: 'end', format: 'number', sortable: true },
  { key: 'enrollment_variation_rate', label: 'Variación', align: 'end', format: 'signed-percent', sortable: true },
  { key: 'dropout_rate', label: 'Deserción', align: 'end', format: 'percent', sortable: true },
  { key: 'failure_rate', label: 'Reprobación', align: 'end', format: 'percent', sortable: true },
  { key: 'high_risk_active_students', label: 'En riesgo alto', align: 'end', format: 'number', sortable: true },
]
</script>

<template>
  <section class="page" aria-labelledby="page-title">
    <PageHeader
      title="Comparativa institucional"
      description="Sedes y carreras ordenadas de mayor a menor deserción. La matrícula corresponde al periodo seleccionado."
      :updated-at="updatedAt"
    />

    <FilterBar v-model="filters.selection" :options="filters.options" :fields="['modality', 'shift']" />

    <LoadingState v-if="loading && !comparison" label="Cargando comparativa" />
    <ErrorState v-else-if="error" :message="error" @retry="load" />

    <div v-else-if="comparison" class="page-body" :class="{ 'is-refreshing': loading }" :aria-busy="loading ? 'true' : 'false'">
      <div class="chart-grid">
        <ChartPanel
          title="Deserción por carrera"
          description="Selecciona una barra para abrir la carrera."
          type="bar"
          horizontal
          clickable
          value-format="percent"
          :labels="careers.map((c) => c.label)"
          :datasets="[
            { label: 'Deserción', data: careers.map((c) => c.dropout_rate), tone: 'loss' },
            { label: 'Reprobación', data: careers.map((c) => c.failure_rate), tone: 'warning' },
          ]"
          @point-click="openCareer"
        />
        <ChartPanel
          title="Deserción por sede"
          type="bar"
          horizontal
          value-format="percent"
          :labels="campuses.map((c) => c.label)"
          :datasets="[
            { label: 'Deserción', data: campuses.map((c) => c.dropout_rate), tone: 'loss' },
            { label: 'Reprobación', data: campuses.map((c) => c.failure_rate), tone: 'warning' },
          ]"
        />
      </div>

      <DataTable caption="Carreras" :columns="columns('career', 'Carrera')" :rows="careers" row-key="career" />
      <DataTable caption="Sedes" :columns="columns('campus', 'Sede')" :rows="campuses" row-key="campus" />
    </div>
  </section>
</template>
