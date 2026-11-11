import { beforeEach, describe, expect, it, vi } from 'vitest'
import { createPinia, setActivePinia } from 'pinia'

vi.mock('@/services/authService', () => ({
  login: vi.fn(),
  logout: vi.fn(() => Promise.resolve()),
  me: vi.fn(),
}))
vi.mock('@/services/dashboardService', () => ({
  fetchFilters: vi.fn(),
}))

import * as authService from '@/services/authService'
import * as dashboardService from '@/services/dashboardService'
import { useAuthStore } from '@/stores/auth'
import { useFiltersStore } from '@/stores/filters'

const coordinator = {
  id: 2, name: 'Coordinación TDS Santa Tecla', email: 'c@itca.edu.sv', role: 'coordination',
  scope: { career_code: 'TDS', campus_code: 'STE' },
}

beforeEach(() => {
  localStorage.clear()
  setActivePinia(createPinia())
  vi.clearAllMocks()
})

describe('auth store', () => {
  it('stores and persists the session after login', async () => {
    authService.login.mockResolvedValue({ token: 'abc', user: coordinator })
    const auth = useAuthStore()

    await auth.login('c@itca.edu.sv', 'secret')

    expect(auth.isAuthenticated).toBe(true)
    expect(auth.isDirection).toBe(false)
    expect(JSON.parse(localStorage.getItem('itca.auth')).token).toBe('abc')
  })

  it('restores a persisted session', () => {
    localStorage.setItem('itca.auth', JSON.stringify({ token: 'abc', user: coordinator }))
    expect(useAuthStore().user.name).toBe('Coordinación TDS Santa Tecla')
  })

  it('clears everything on logout even if the API call fails', async () => {
    authService.logout.mockRejectedValue(new Error('offline'))
    localStorage.setItem('itca.auth', JSON.stringify({ token: 'abc', user: coordinator }))
    const auth = useAuthStore()

    await auth.logout()

    expect(auth.isAuthenticated).toBe(false)
    expect(localStorage.getItem('itca.auth')).toBeNull()
  })
})

describe('filters store', () => {
  it('only sends active filters as query params', () => {
    const filters = useFiltersStore()
    filters.period = '2025-I'
    filters.shift = 'evening'

    expect(filters.queryParams).toEqual({ period: '2025-I', shift: 'evening' })
  })

  it('loads options and defaults to the current period', async () => {
    dashboardService.fetchFilters.mockResolvedValue({
      data: {
        current_period: '2026-II',
        periods: [{ code: '2026-I' }, { code: '2026-II' }],
        careers: [{ code: 'TDS', name: 'Técnico' }],
        campuses: [{ code: 'STE', name: 'Santa Tecla' }],
        modalities: ['in_person'],
        shifts: ['morning'],
      },
      meta: {},
    })
    const filters = useFiltersStore()

    await filters.loadOptions()

    expect(filters.period).toBe('2026-II')
    expect(filters.options.careers).toHaveLength(1)
  })

  it('persists the selection and resets it', () => {
    const filters = useFiltersStore()
    filters.setFilter('career', 'IDS')
    expect(JSON.parse(localStorage.getItem('itca.filters')).career).toBe('IDS')

    filters.reset()
    expect(filters.career).toBeNull()
  })
})
