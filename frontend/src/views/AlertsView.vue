<script setup>
import { computed, onMounted, ref, watch } from 'vue'
import PageHeader from '@/components/PageHeader.vue'
import FilterBar from '@/components/FilterBar.vue'
import IndicatorCard from '@/components/IndicatorCard.vue'
import AlertCard from '@/components/AlertCard.vue'
import LoadingState from '@/components/LoadingState.vue'
import ErrorState from '@/components/ErrorState.vue'
import { fetchAlerts } from '@/services/dashboardService'
import { useAuthStore } from '@/stores/auth'
import { useFiltersStore } from '@/stores/filters'
import { formatValue } from '@/utils/format'
import { RULE_LABELS, labelFor } from '@/utils/labels'

const auth = useAuthStore()
const filters = useFiltersStore()

const alerts = ref(null)
const updatedAt = ref('')
const loading = ref(true)
const error = ref('')

async function load() {
  loading.value = true
  error.value = ''
  try {
    await filters.ensureOptions()
    const { period, ...params } = filters.queryParams
    const response = await fetchAlerts(params)
    alerts.value = response.data
    updatedAt.value = response.meta.data_updated_at
  } catch (e) {
    error.value = e.userMessage ?? 'No se pudieron cargar las alertas.'
  } finally {
    loading.value = false
  }
}

onMounted(load)
watch(() => filters.queryParams, load, { deep: true })

const correlation = computed(() => alerts.value?.correlation)
const pct = (value) => formatValue(value, 'percent')
</script>

<template>
  <section class="page" aria-labelledby="page-title">
    <PageHeader
      title="Alertas"
      description="Hallazgos de la minería de datos: materias que frenan a los estudiantes y quiénes están en riesgo hoy."
      :updated-at="updatedAt"
    />

    <FilterBar
      v-model="filters.selection"
      :options="filters.options"
      :locked="auth.lockedFilters"
      :show-period="false"
    />

    <LoadingState v-if="loading && !alerts" label="Cargando alertas" />
    <ErrorState v-else-if="error" :message="error" @retry="load" />

    <div v-else-if="alerts" class="page-body" :class="{ 'is-refreshing': loading }" :aria-busy="loading ? 'true' : 'false'">
      <AlertCard
        v-if="correlation"
        severity="info"
        title="Reprobar al inicio anticipa la deserción"
        :subtitle="correlation.career ? 'Hallazgo para tu carrera' : 'Hallazgo institucional'"
      >
        <p>
          Quienes reprueban dos o más materias en su primer ciclo desertan en un
          <strong>{{ pct(correlation.dropout_rate_early) }}</strong>, frente a un
          <strong>{{ pct(correlation.dropout_rate_rest) }}</strong> del resto: un riesgo
          {{ formatValue(correlation.relative_risk, 'decimal') }} veces mayor
          (coeficiente phi {{ formatValue(correlation.phi, 'decimal') }}, {{ correlation.students }} estudiantes).
        </p>
      </AlertCard>

      <section class="page-section" aria-labelledby="risk-title">
        <h2 id="risk-title">Estudiantes activos por nivel de riesgo</h2>
        <div class="ledger">
          <IndicatorCard label="Riesgo alto" :value="alerts.risk.segments.high" tone="loss" />
          <IndicatorCard label="Riesgo medio" :value="alerts.risk.segments.medium" tone="warning" />
          <IndicatorCard label="Riesgo bajo" :value="alerts.risk.segments.low" tone="retention" />
        </div>
        <div v-if="alerts.risk.top_rules.length" class="rules">
          <h3>Por qué están en riesgo alto</h3>
          <ul>
            <li v-for="rule in alerts.risk.top_rules" :key="rule.rule">
              <span>{{ labelFor(RULE_LABELS, rule.rule) }}</span>
              <strong>{{ rule.students }}</strong>
            </li>
          </ul>
        </div>
      </section>

      <section class="page-section" aria-labelledby="bottleneck-title">
        <h2 id="bottleneck-title">Materias cuello de botella</h2>
        <p class="section-intro">
          Reprueban al menos el 30 % y quienes las reprueban desertan más que el promedio de su carrera.
        </p>
        <p v-if="!alerts.bottlenecks.length" class="section-intro">No se detectaron cuellos de botella en esta selección.</p>
        <div class="card-grid">
          <AlertCard
            v-for="item in alerts.bottlenecks"
            :key="item.module"
            :severity="item.severity"
            :title="item.module_name"
            :subtitle="`${item.career_name}, ciclo ${item.curriculum_cycle}`"
            action-label="Ver carrera"
            :action-to="{ name: 'career-detail', params: { code: item.career } }"
          >
            <dl class="facts">
              <div>
                <dt>Reprobación</dt>
                <dd>{{ pct(item.failure_rate) }}</dd>
              </div>
              <div>
                <dt>Deserción tras reprobar</dt>
                <dd>{{ pct(item.dropout_after_failure_rate) }}</dd>
              </div>
              <div>
                <dt>Deserción de la carrera</dt>
                <dd>{{ pct(item.career_dropout_rate) }}</dd>
              </div>
            </dl>
          </AlertCard>
        </div>
      </section>
    </div>
  </section>
</template>

<style scoped>
.rules {
  display: grid;
  gap: var(--space-2);
  padding: var(--space-4);
  background: var(--color-surface);
  border: 1px solid var(--color-rule);
  border-radius: var(--radius-md);
}

.rules ul {
  list-style: none;
  margin: 0;
  padding: 0;
}

.rules li {
  display: flex;
  justify-content: space-between;
  gap: var(--space-4);
  padding: var(--space-2) 0;
  border-bottom: 1px solid var(--color-rule);
  font-size: var(--text-sm);
}

.rules li:last-child {
  border-bottom: 0;
}

.facts {
  display: grid;
  grid-template-columns: repeat(3, minmax(0, 1fr));
  gap: var(--space-2);
  margin: 0;
}

.facts dt {
  color: var(--color-ink-muted);
  font-size: var(--text-xs);
}

.facts dd {
  margin: 0;
  font-weight: 700;
  font-size: var(--text-md);
}
</style>
