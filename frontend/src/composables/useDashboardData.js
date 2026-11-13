import { onMounted, watch } from 'vue'
import { useFiltersStore } from '@/stores/filters'
import { useAsyncData } from './useAsyncData'

/**
 * Binds a dashboard request to the global filters: it waits for the filter options, then
 * fetches once and again whenever the selection (or any extra source) changes.
 */
export function useDashboardData(fetcher, { sources = [], fallbackMessage } = {}) {
  const filters = useFiltersStore()
  const state = useAsyncData(() => fetcher(filters.queryParams), { fallbackMessage })

  async function reload() {
    if (filters.loaded) return state.reload()
    try {
      // Loading the options flips `loaded`, which triggers the watcher below.
      await filters.ensureOptions()
    } catch (e) {
      state.error.value = e?.userMessage ?? fallbackMessage ?? 'No se pudieron cargar los filtros.'
      state.loading.value = false
    }
  }

  watch(
    [() => filters.loaded, () => filters.queryParams, ...sources],
    () => {
      if (filters.loaded) state.reload()
    },
    { deep: true },
  )

  onMounted(reload)

  return { ...state, reload }
}
