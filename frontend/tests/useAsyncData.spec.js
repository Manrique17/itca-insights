import { describe, expect, it } from 'vitest'
import { flushPromises } from '@vue/test-utils'
import { useAsyncData } from '@/composables/useAsyncData'

function deferred() {
  let resolve
  let reject
  const promise = new Promise((res, rej) => {
    resolve = res
    reject = rej
  })
  return { promise, resolve, reject }
}

describe('useAsyncData', () => {
  it('starts in the loading state with no data', () => {
    const state = useAsyncData(() => new Promise(() => {}))
    expect(state.loading.value).toBe(true)
    expect(state.data.value).toBeNull()
  })

  it('stores data and meta from the API envelope', async () => {
    const state = useAsyncData(() => Promise.resolve({ data: { total: 5 }, meta: { data_updated_at: 'x' } }))
    await state.reload()

    expect(state.data.value).toEqual({ total: 5 })
    expect(state.updatedAt.value).toBe('x')
    expect(state.loading.value).toBe(false)
    expect(state.error.value).toBe('')
  })

  it('exposes the user-facing message when the request fails', async () => {
    const state = useAsyncData(() => Promise.reject({ userMessage: 'Sin conexión.' }), {
      fallbackMessage: 'No se pudo cargar.',
    })
    await state.reload()

    expect(state.error.value).toBe('Sin conexión.')
    expect(state.loading.value).toBe(false)
  })

  it('falls back to a generic message for unexpected errors', async () => {
    const state = useAsyncData(() => Promise.reject(new Error('boom')), { fallbackMessage: 'No se pudo cargar.' })
    await state.reload()
    expect(state.error.value).toBe('No se pudo cargar.')
  })

  it('keeps only the latest response when requests overlap', async () => {
    const first = deferred()
    const second = deferred()
    const calls = [first, second]
    const state = useAsyncData(() => calls.shift().promise)

    state.reload()
    state.reload()
    second.resolve({ data: 'newer', meta: {} })
    await flushPromises()
    first.resolve({ data: 'older', meta: {} })
    await flushPromises()

    expect(state.data.value).toBe('newer')
    expect(state.loading.value).toBe(false)
  })

  it('ignores the error of a superseded request', async () => {
    const first = deferred()
    const second = deferred()
    const calls = [first, second]
    const state = useAsyncData(() => calls.shift().promise)

    state.reload()
    state.reload()
    second.resolve({ data: 'ok', meta: {} })
    await flushPromises()
    first.reject({ userMessage: 'Error viejo' })
    await flushPromises()

    expect(state.error.value).toBe('')
    expect(state.data.value).toBe('ok')
  })
})
