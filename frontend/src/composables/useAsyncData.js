import { computed, ref } from 'vue'

/**
 * Loading, error and data state for one API request. Every call to `reload` gets a sequence
 * number; responses from superseded calls are discarded, so a slow old request can never
 * overwrite the result of a newer selection.
 */
export function useAsyncData(fetcher, { fallbackMessage = 'No se pudo cargar la información.' } = {}) {
  const data = ref(null)
  const meta = ref(null)
  const error = ref('')
  const loading = ref(true)
  let latestRequest = 0

  async function reload() {
    const request = ++latestRequest
    loading.value = true
    error.value = ''
    try {
      const response = await fetcher()
      if (request !== latestRequest) return
      data.value = response.data
      meta.value = response.meta
    } catch (e) {
      if (request !== latestRequest) return
      error.value = e?.userMessage ?? fallbackMessage
    } finally {
      if (request === latestRequest) loading.value = false
    }
  }

  const updatedAt = computed(() => meta.value?.data_updated_at ?? '')

  return { data, meta, error, loading, updatedAt, reload }
}
