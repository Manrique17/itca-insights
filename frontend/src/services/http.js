import axios from 'axios'
import { useAuthStore } from '@/stores/auth'

const http = axios.create({
  baseURL: import.meta.env.VITE_API_URL ?? '/api',
  headers: { Accept: 'application/json' },
  timeout: 15000,
})

http.interceptors.request.use((config) => {
  const auth = useAuthStore()
  if (auth.token) {
    config.headers.Authorization = `Bearer ${auth.token}`
  }
  return config
})

http.interceptors.response.use(
  (response) => response,
  (error) => {
    const status = error.response?.status
    if (status === 401) {
      useAuthStore().clearSession()
    }
    error.userMessage = messageFor(status, error.config?.url)
    return Promise.reject(error)
  },
)

function messageFor(status, url = '') {
  if (!status) return 'No se pudo conectar con el servidor. Revisa tu conexión e inténtalo de nuevo.'
  if (status === 401) return 'Tu sesión expiró. Inicia sesión de nuevo.'
  if (status === 403) return 'No tienes acceso a esta información.'
  if (status === 404) return 'No se encontró la información solicitada.'
  if (status === 422 && url.includes('/auth/login')) return 'Correo o contraseña incorrectos.'
  if (status === 422) return 'Algún filtro no es válido. Revisa la selección.'
  if (status === 429) return 'Demasiados intentos. Espera un minuto e inténtalo de nuevo.'
  return 'El servidor tuvo un problema. Inténtalo de nuevo en unos minutos.'
}

export default http
