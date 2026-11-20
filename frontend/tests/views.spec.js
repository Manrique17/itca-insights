import { beforeEach, describe, expect, it, vi } from 'vitest'
import { flushPromises, mount } from '@vue/test-utils'
import { createPinia, setActivePinia } from 'pinia'
import { createMemoryHistory, createRouter } from 'vue-router'
import { defineComponent, h } from 'vue'

const charts = []
vi.mock('vue-chartjs', () => {
  const stub = (name) =>
    defineComponent({
      name,
      props: ['data', 'options'],
      setup(props) {
        charts.push(props)
        return () => h('canvas')
      },
    })
  return { Line: stub('Line'), Bar: stub('Bar') }
})

vi.mock('@/services/dashboardService', () => ({
  fetchFilters: vi.fn(),
  fetchSummary: vi.fn(),
  fetchEnrollmentTrends: vi.fn(),
  fetchDropout: vi.fn(),
  fetchAlerts: vi.fn(),
  fetchCareer: vi.fn(),
  fetchComparison: vi.fn(),
}))

import * as api from '@/services/dashboardService'
import { routes } from '@/router/routes'
import { useAuthStore } from '@/stores/auth'
import SummaryView from '@/views/SummaryView.vue'
import DropoutView from '@/views/DropoutView.vue'
import AlertsView from '@/views/AlertsView.vue'

const meta = { scope: {}, data_updated_at: '2026-11-11 03:22:14.37738+00' }
const periods = [
  { code: '2025-II', year: 2025, cycle_number: 2, is_in_progress: false, dropout_determinable: true },
  { code: '2026-I', year: 2026, cycle_number: 1, is_in_progress: false, dropout_determinable: false },
]
const byCareer = [
  { career: 'IDS', label: 'Ingeniería en Desarrollo de Software', cohort_size: 209, dropout_rate: 0.2823 },
  { career: 'TDS', label: 'Técnico en Ingeniería de Desarrollo de Software', cohort_size: 570, dropout_rate: 0.2053 },
]
const dropout = {
  by_period: [{ period: '2025-II', enrollments: 659, dropouts: 41, dropout_rate: 0.0622 }],
  by_cohort: [{ cohort: '2020-I', cohort_size: 135, dropouts: 45, graduates: 77, active_students: 11, dropout_rate: 0.3333 }],
  by_shift: [{ shift: 'evening', cohort_size: 382, dropout_rate: 0.2932 }],
  by_career: byCareer,
}

async function mountView(component, path = '/') {
  const pinia = createPinia()
  setActivePinia(pinia)
  const auth = useAuthStore()
  auth.token = 'abc'
  auth.user = { id: 1, name: 'Dirección', role: 'direction', scope: null }
  const router = createRouter({ history: createMemoryHistory(), routes })
  await router.push(path)
  const wrapper = mount(component, { global: { plugins: [pinia, router] } })
  await flushPromises()
  return { wrapper, router }
}

beforeEach(() => {
  localStorage.clear()
  charts.length = 0
  vi.clearAllMocks()
  api.fetchFilters.mockResolvedValue({
    data: { current_period: '2026-I', periods, careers: [], campuses: [], modalities: [], shifts: [] },
    meta,
  })
})

describe('SummaryView', () => {
  beforeEach(() => {
    api.fetchSummary.mockResolvedValue({
      data: {
        period: periods[1],
        enrollments: 695, students: 695, previous_enrollments: 659, enrollment_variation_rate: 0.0546,
        withdrawals: 23, reinstatements: 18, dropouts: null, dropout_rate: null,
        failure_rate: 0.1992, avg_grade: 7.33, high_risk_active_students: 171, bottleneck_modules: 12,
      },
      meta,
    })
    api.fetchEnrollmentTrends.mockResolvedValue({ data: { total: [{ period: '2025-II', enrollments: 659 }], breakdown: null }, meta })
    api.fetchDropout.mockResolvedValue({ data: dropout, meta })
  })

  it('loads the current period and renders the KPI ledger', async () => {
    const { wrapper } = await mountView(SummaryView)

    expect(api.fetchSummary).toHaveBeenCalledWith({ period: '2026-I' })
    expect(api.fetchSummary).toHaveBeenCalledTimes(1)
    expect(wrapper.text()).toContain('Periodo 2026-I')
    expect(wrapper.text()).toContain('695')
    expect(wrapper.text()).toContain('19.9%')
    expect(wrapper.text()).toContain('Se confirma tras dos ciclos sin matrícula.')
    expect(wrapper.text()).toContain('171 estudiantes activos en riesgo alto')
  })

  it('dims the current data while a new selection loads', async () => {
    const { wrapper } = await mountView(SummaryView)
    let resolve
    api.fetchSummary.mockReturnValueOnce(new Promise((r) => { resolve = r }))

    await wrapper.findAll('input[type="radio"]')[0].setValue(true)
    await flushPromises()

    const body = wrapper.get('.page-body')
    expect(body.classes()).toContain('is-refreshing')
    expect(body.attributes('aria-busy')).toBe('true')
    expect(wrapper.text()).toContain('695')

    resolve({ data: { ...(await api.fetchSummary.mock.results[0].value).data }, meta })
    await flushPromises()
    expect(wrapper.get('.page-body').classes()).not.toContain('is-refreshing')
  })

  it('ignores a slow response that arrives after a newer selection', async () => {
    const { wrapper } = await mountView(SummaryView)
    const base = (await api.fetchSummary.mock.results[0].value).data
    let resolveSlow
    let resolveFast
    api.fetchSummary
      .mockReturnValueOnce(new Promise((r) => { resolveSlow = r }))
      .mockReturnValueOnce(new Promise((r) => { resolveFast = r }))

    const radios = wrapper.findAll('input[type="radio"]')
    await radios[0].setValue(true)
    await flushPromises()
    await radios[1].setValue(true)
    await flushPromises()

    resolveFast({ data: { ...base, enrollments: 2222 }, meta })
    await flushPromises()
    resolveSlow({ data: { ...base, enrollments: 1111 }, meta })
    await flushPromises()

    expect(wrapper.text()).toContain('2,222')
    expect(wrapper.text()).not.toContain('1,111')
  })

  it('shows the error state with a retry when the API fails', async () => {
    api.fetchSummary.mockRejectedValueOnce({ userMessage: 'No se pudo conectar con el servidor.' })
    const { wrapper } = await mountView(SummaryView)

    expect(wrapper.get('[role="alert"]').text()).toContain('No se pudo conectar con el servidor.')
    await wrapper.get('[role="alert"] button').trigger('click')
    await flushPromises()
    expect(wrapper.find('[role="alert"]').exists()).toBe(false)
  })
})

describe('DropoutView', () => {
  it('opens the career detail when a career bar is clicked', async () => {
    api.fetchDropout.mockResolvedValue({ data: dropout, meta })
    const { router } = await mountView(DropoutView, '/desercion')

    const careerChart = charts.find((c) => [c.data.labels[0]].flat().join(' ') === 'Ingeniería en Desarrollo de Software')
    careerChart.options.onClick({}, [{ index: 0, datasetIndex: 0 }])
    await flushPromises()

    await vi.waitFor(() => expect(router.currentRoute.value.fullPath).toBe('/carreras/IDS'), { timeout: 5000 })
  })
})

describe('AlertsView', () => {
  it('reflects the mining findings as alert cards linked to careers', async () => {
    api.fetchAlerts.mockResolvedValue({
      data: {
        bottlenecks: [{
          module: 'THC012', module_name: 'Matemática Aplicada', curriculum_cycle: 1, career: 'THC',
          career_name: 'Técnico en Hardware Computacional', failure_rate: 0.4043, dropout_after_failure_rate: 0.2647,
          career_dropout_rate: 0.1719, dropout_lift: 1.54, students_failed: 70, severity: 'high',
        }],
        risk: { segments: { high: 171, medium: 246, low: 273 }, top_rules: [{ rule: 'R1_EARLY_FAILURE', students: 129 }] },
        correlation: {
          career: null, students: 1454, dropout_rate_early: 0.4444, dropout_rate_rest: 0.1499, phi: 0.3055, relative_risk: 2.9648,
        },
      },
      meta,
    })
    const { wrapper } = await mountView(AlertsView, '/alertas')

    expect(wrapper.text()).toContain('44.4%')
    expect(wrapper.text()).toContain('2 o más materias reprobadas en el primer ciclo')
    const card = wrapper.findAll('article').find((a) => a.text().includes('Matemática Aplicada'))
    expect(card.classes()).toContain('is-high')
    expect(card.get('a').attributes('href')).toBe('/carreras/THC')
  })
})
