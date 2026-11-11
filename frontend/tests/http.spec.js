import { beforeEach, describe, expect, it } from 'vitest'
import { createPinia, setActivePinia } from 'pinia'
import http from '@/services/http'
import { useAuthStore } from '@/stores/auth'

function respondWith(status, data = {}) {
  http.defaults.adapter = (config) => {
    const response = { data, status, statusText: '', headers: {}, config }
    return status < 400
      ? Promise.resolve(response)
      : Promise.reject(Object.assign(new Error(`HTTP ${status}`), { response, config, isAxiosError: true }))
  }
}

beforeEach(() => {
  localStorage.clear()
  setActivePinia(createPinia())
})

describe('http client', () => {
  it('attaches the bearer token', async () => {
    useAuthStore().token = 'abc'
    let sent
    http.defaults.adapter = (config) => {
      sent = config
      return Promise.resolve({ data: {}, status: 200, statusText: '', headers: {}, config })
    }

    await http.get('/summary')

    expect(sent.headers.Authorization).toBe('Bearer abc')
    expect(sent.headers.Accept).toBe('application/json')
  })

  it('clears the session when the API answers 401', async () => {
    const auth = useAuthStore()
    auth.token = 'expired'
    auth.user = { id: 1, role: 'direction' }
    respondWith(401, { message: 'Unauthenticated.' })

    await expect(http.get('/summary')).rejects.toThrow()
    expect(auth.isAuthenticated).toBe(false)
  })

  it('turns API errors into Spanish messages', async () => {
    respondWith(422, { message: 'The provided credentials are incorrect.' })
    const error = await http.post('/auth/login', {}).catch((e) => e)
    expect(error.userMessage).toBe('Correo o contraseña incorrectos.')

    respondWith(429)
    const throttled = await http.post('/auth/login', {}).catch((e) => e)
    expect(throttled.userMessage).toMatch(/Demasiados intentos/)
  })
})
