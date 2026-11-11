import { computed, ref } from 'vue'
import { defineStore } from 'pinia'
import { fetchFilters } from '@/services/dashboardService'
import { readJson, writeJson } from './storage'

const STORAGE_KEY = 'itca.filters'
export const FILTER_KEYS = ['period', 'career', 'campus', 'modality', 'shift']

const emptyOptions = () => ({
  currentPeriod: null,
  periods: [],
  careers: [],
  campuses: [],
  modalities: [],
  shifts: [],
})

export const useFiltersStore = defineStore('filters', () => {
  const saved = readJson(STORAGE_KEY) ?? {}
  const selection = Object.fromEntries(FILTER_KEYS.map((key) => [key, ref(saved[key] ?? null)]))
  const options = ref(emptyOptions())
  const loaded = ref(false)

  const queryParams = computed(() =>
    Object.fromEntries(
      FILTER_KEYS.filter((key) => selection[key].value).map((key) => [key, selection[key].value]),
    ),
  )

  const selectedPeriod = computed(() =>
    options.value.periods.find((period) => period.code === selection.period.value) ?? null,
  )

  function persist() {
    writeJson(STORAGE_KEY, Object.fromEntries(FILTER_KEYS.map((key) => [key, selection[key].value])))
  }

  function setFilter(key, value) {
    selection[key].value = value || null
    persist()
  }

  function keepIfAvailable(key, available) {
    if (selection[key].value && !available.includes(selection[key].value)) {
      selection[key].value = null
    }
  }

  async function loadOptions() {
    const { data } = await fetchFilters()
    options.value = {
      currentPeriod: data.current_period,
      periods: data.periods,
      careers: data.careers,
      campuses: data.campuses,
      modalities: data.modalities,
      shifts: data.shifts,
    }

    if (!data.periods.some((period) => period.code === selection.period.value)) {
      selection.period.value = data.current_period
    }
    keepIfAvailable('career', data.careers.map((career) => career.code))
    keepIfAvailable('campus', data.campuses.map((campus) => campus.code))
    keepIfAvailable('modality', data.modalities)
    keepIfAvailable('shift', data.shifts)

    loaded.value = true
    persist()
  }

  function reset() {
    FILTER_KEYS.forEach((key) => {
      selection[key].value = null
    })
    options.value = emptyOptions()
    loaded.value = false
    localStorage.removeItem(STORAGE_KEY)
  }

  return { ...selection, options, loaded, queryParams, selectedPeriod, setFilter, loadOptions, reset }
})
