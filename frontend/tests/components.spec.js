import { describe, expect, it, vi } from 'vitest'
import { mount } from '@vue/test-utils'
import { defineComponent, h } from 'vue'
import { createMemoryHistory, createRouter } from 'vue-router'

let lastChartProps = null
vi.mock('vue-chartjs', () => {
  const stub = (name) =>
    defineComponent({
      name,
      props: ['data', 'options'],
      setup(props) {
        lastChartProps = props
        return () => h('canvas', { 'data-chart': name })
      },
    })
  return { Line: stub('Line'), Bar: stub('Bar') }
})

import IndicatorCard from '@/components/IndicatorCard.vue'
import FilterBar from '@/components/FilterBar.vue'
import DataTable from '@/components/DataTable.vue'
import AlertCard from '@/components/AlertCard.vue'
import ChartPanel from '@/components/ChartPanel.vue'
import LoadingState from '@/components/LoadingState.vue'
import ErrorState from '@/components/ErrorState.vue'

const periods = [
  { code: '2025-I', year: 2025, cycle_number: 1, is_in_progress: false, dropout_determinable: true },
  { code: '2025-II', year: 2025, cycle_number: 2, is_in_progress: false, dropout_determinable: true },
  { code: '2026-I', year: 2026, cycle_number: 1, is_in_progress: false, dropout_determinable: false },
  { code: '2026-II', year: 2026, cycle_number: 2, is_in_progress: true, dropout_determinable: false },
]

const options = {
  periods,
  careers: [{ code: 'TDS', name: 'Técnico en Desarrollo de Software' }, { code: 'IDS', name: 'Ingeniería' }],
  campuses: [{ code: 'STE', name: 'Sede Central Santa Tecla' }],
  modalities: ['in_person', 'virtual'],
  shifts: ['morning', 'evening'],
}

describe('IndicatorCard', () => {
  it('formats the value and the variation', () => {
    const wrapper = mount(IndicatorCard, {
      props: { label: 'Matrícula', value: 695, delta: 0.0893, deltaLabel: 'vs. 2024-II', increaseIs: 'good' },
    })
    expect(wrapper.get('.value').text()).toBe('695')
    expect(wrapper.get('.delta').text()).toContain('+8.9%')
    expect(wrapper.get('.delta').classes()).toContain('is-good')
  })

  it('marks a rising loss indicator as bad', () => {
    const wrapper = mount(IndicatorCard, {
      props: { label: 'Reprobación', value: 0.21, format: 'percent', delta: 0.02, increaseIs: 'bad' },
    })
    expect(wrapper.get('.value').text()).toBe('21.0%')
    expect(wrapper.get('.delta').classes()).toContain('is-bad')
  })

  it('explains values that are not available yet', () => {
    const wrapper = mount(IndicatorCard, {
      props: { label: 'Deserción', value: null, format: 'percent', unavailableReason: 'Aún no se puede determinar.' },
    })
    expect(wrapper.get('.value').text()).toBe('N/D')
    expect(wrapper.get('.note').text()).toBe('Aún no se puede determinar.')
  })
})

describe('FilterBar', () => {
  const model = { period: '2025-I', career: null, campus: null, modality: null, shift: null }

  it('renders the period ruler as an accessible radio group', () => {
    const wrapper = mount(FilterBar, { props: { modelValue: model, options } })
    const radios = wrapper.findAll('input[type="radio"]')
    expect(wrapper.get('fieldset legend').text()).toBe('Periodo')
    expect(radios).toHaveLength(4)
    expect(radios[0].element.checked).toBe(true)
    expect(wrapper.find('[data-period="2026-II"]').classes()).toContain('is-in-progress')
  })

  it('emits the new selection when a period or select changes', async () => {
    const wrapper = mount(FilterBar, { props: { modelValue: model, options } })

    await wrapper.findAll('input[type="radio"]')[3].setValue(true)
    expect(wrapper.emitted('update:modelValue')[0][0]).toMatchObject({ period: '2026-II' })

    await wrapper.get('select#filter-shift').setValue('evening')
    expect(wrapper.emitted('update:modelValue')[1][0]).toMatchObject({ shift: 'evening' })
  })

  it('shows Spanish labels and locks single-option scopes', () => {
    const wrapper = mount(FilterBar, { props: { modelValue: model, options, locked: ['campus'] } })
    expect(wrapper.get('select#filter-shift').text()).toContain('Nocturna')
    expect(wrapper.get('select#filter-campus').attributes('disabled')).toBeDefined()
  })

  it('can hide the period ruler and individual fields', () => {
    const wrapper = mount(FilterBar, { props: { modelValue: model, options, showPeriod: false, fields: ['shift'] } })
    expect(wrapper.find('fieldset').exists()).toBe(false)
    expect(wrapper.findAll('select')).toHaveLength(1)
  })
})

describe('DataTable', () => {
  const columns = [
    { key: 'name', label: 'Materia', sortable: true },
    { key: 'failure_rate', label: 'Reprobación', format: 'percent', align: 'end', sortable: true },
  ]
  const rows = [
    { code: 'A', name: 'Álgebra', failure_rate: 0.2 },
    { code: 'B', name: 'Cálculo', failure_rate: 0.45 },
  ]

  it('renders a captioned table with formatted cells', () => {
    const wrapper = mount(DataTable, { props: { columns, rows, rowKey: 'code', caption: 'Reprobación por materia' } })
    expect(wrapper.get('caption').text()).toBe('Reprobación por materia')
    expect(wrapper.findAll('tbody tr')[1].text()).toContain('45.0%')
  })

  it('sorts by a column and exposes aria-sort', async () => {
    const wrapper = mount(DataTable, { props: { columns, rows, rowKey: 'code', caption: 'Tabla' } })
    const header = wrapper.findAll('th')[1]

    await header.get('button').trigger('click')
    expect(header.attributes('aria-sort')).toBe('descending')
    expect(wrapper.findAll('tbody tr')[0].text()).toContain('Cálculo')

    await header.get('button').trigger('click')
    expect(header.attributes('aria-sort')).toBe('ascending')
    expect(wrapper.findAll('tbody tr')[0].text()).toContain('Álgebra')
  })

  it('shows an empty message when there are no rows', () => {
    const wrapper = mount(DataTable, { props: { columns, rows: [], rowKey: 'code', caption: 'Tabla' } })
    expect(wrapper.get('tbody').text()).toContain('No hay datos para esta selección.')
  })
})

describe('AlertCard', () => {
  it('shows severity, content and a link to act on it', async () => {
    const router = createRouter({ history: createMemoryHistory(), routes: [{ path: '/:p(.*)*', component: { render: () => null } }] })
    const wrapper = mount(AlertCard, {
      props: { severity: 'high', title: 'Matemática Aplicada', actionLabel: 'Ver carrera', actionTo: '/carreras/THC' },
      slots: { default: '<p>Reprueba el 40.4%</p>' },
      global: { plugins: [router] },
    })
    expect(wrapper.classes()).toContain('is-high')
    expect(wrapper.get('.severity').text()).toBe('Severidad alta')
    expect(wrapper.text()).toContain('Reprueba el 40.4%')
    expect(wrapper.get('a').attributes('href')).toBe('/carreras/THC')
  })
})

describe('ChartPanel', () => {
  const props = {
    title: 'Matrícula por periodo',
    type: 'bar',
    labels: ['2025-I', '2025-II'],
    datasets: [{ label: 'Matrículas', data: [695, 659], tone: 'retention' }],
  }

  it('renders a figure with a caption and an accessible data table', () => {
    const wrapper = mount(ChartPanel, { props })
    expect(wrapper.get('figcaption').text()).toContain('Matrícula por periodo')
    expect(wrapper.find('[data-chart="Bar"]').exists()).toBe(true)
    expect(wrapper.findAll('.chart-data tbody tr')).toHaveLength(2)
    expect(lastChartProps.data.datasets[0].backgroundColor).toBe('#2f6f73')
  })

  it('paints negative values with the negative tone', () => {
    mount(ChartPanel, {
      props: { ...props, datasets: [{ label: 'Variación', data: [0.05, -0.02], tone: 'retention', negativeTone: 'loss' }] },
    })
    expect(lastChartProps.data.datasets[0].backgroundColor).toEqual(['#2f6f73', '#a6372e'])
  })

  it('emits the clicked point', () => {
    const wrapper = mount(ChartPanel, { props })
    lastChartProps.options.onClick({}, [{ index: 1, datasetIndex: 0 }])
    expect(wrapper.emitted('point-click')[0][0]).toEqual({ index: 1, label: '2025-II', datasetIndex: 0, value: 659 })
  })
})

describe('LoadingState and ErrorState', () => {
  it('announces loading', () => {
    const wrapper = mount(LoadingState, { props: { label: 'Cargando resumen' } })
    expect(wrapper.attributes('aria-busy')).toBe('true')
    expect(wrapper.text()).toContain('Cargando resumen')
  })

  it('shows the error and offers a retry', async () => {
    const wrapper = mount(ErrorState, { props: { message: 'No se pudo conectar con el servidor.' } })
    expect(wrapper.attributes('role')).toBe('alert')
    await wrapper.get('button').trigger('click')
    expect(wrapper.emitted('retry')).toHaveLength(1)
  })
})
