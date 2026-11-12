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
  const selectionRefs = Object.fromEntries(FILTER_KEYS.map((key) => [key, ref(saved[key] ?? null)]))
  const options = ref(emptyOptions())
  const loaded = ref(false)
  let pendingOptions = null

  const queryParams = computed(() =>
    Object.fromEntries(
      FILTER_KEYS.filter((key) => selectionRefs[key].value).map((key) => [key, selectionRefs[key].value]),
    ),
  )

  const selectedPeriod = computed(() =>
    options.value.periods.find((period) => period.code === selectionRefs.period.value) ?? null,
  )

  const selection = computed({
    get: () => Object.fromEntries(FILTER_KEYS.map((key) => [key, selectionRefs[key].value])),
    set: (value) => {
      FILTER_KEYS.forEach((key) => {
        selectionRefs[key].value = value[key] || null
      })
      persist()
    },
  })

  function persist() {
    writeJson(STORAGE_KEY, Object.fromEntries(FILTER_KEYS.map((key) => [key, selectionRefs[key].value])))
  }

  function setFilter(key, value) {
    selectionRefs[key].value = value || null
    persist()
  }

  function keepIfAvailable(key, available) {
    if (selectionRefs[key].value && !available.includes(selectionRefs[key].value)) {
      selectionRefs[key].value = null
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

    if (!data.periods.some((period) => period.code === selectionRefs.period.value)) {
      selectionRefs.period.value = data.current_period
    }
    keepIfAvailable('career', data.careers.map((career) => career.code))
    keepIfAvailable('campus', data.campuses.map((campus) => campus.code))
    keepIfAvailable('modality', data.modalities)
    keepIfAvailable('shift', data.shifts)

    loaded.value = true
    persist()
  }

  function ensureOptions() {
    if (loaded.value) return Promise.resolve()
    pendingOptions ??= loadOptions().finally(() => {
      pendingOptions = null
    })
    return pendingOptions
  }

  function reset() {
    FILTER_KEYS.forEach((key) => {
      selectionRefs[key].value = null
    })
    options.value = emptyOptions()
    loaded.value = false
    localStorage.removeItem(STORAGE_KEY)
  }

  return {
    ...selectionRefs,
    selection,
    options,
    loaded,
    queryParams,
    selectedPeriod,
    setFilter,
    loadOptions,
    ensureOptions,
    reset,
  }
})
