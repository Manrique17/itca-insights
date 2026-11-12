import { computed, ref } from 'vue'
import { defineStore } from 'pinia'
import * as authService from '@/services/authService'
import { useFiltersStore } from './filters'
import { readJson, writeJson } from './storage'

const STORAGE_KEY = 'itca.auth'

export const ROLE_LABELS = {
  direction: 'Dirección',
  coordination: 'Coordinación',
}

export const useAuthStore = defineStore('auth', () => {
  const saved = readJson(STORAGE_KEY)
  const token = ref(saved?.token ?? null)
  const user = ref(saved?.user ?? null)

  const isAuthenticated = computed(() => Boolean(token.value && user.value))
  const role = computed(() => user.value?.role ?? null)
  const isDirection = computed(() => role.value === 'direction')
  const roleLabel = computed(() => ROLE_LABELS[role.value] ?? '')
  // Coordination users are pinned to their career and campus by the API; the UI mirrors that.
  const lockedFilters = computed(() => (isDirection.value ? [] : ['career', 'campus']))

  async function login(email, password) {
    const session = await authService.login(email, password)
    token.value = session.token
    user.value = session.user
    writeJson(STORAGE_KEY, { token: token.value, user: user.value })
  }

  async function logout() {
    try {
      if (token.value) await authService.logout()
    } catch {
      // The local session is cleared regardless; an expired token cannot be revoked anyway.
    } finally {
      clearSession()
    }
  }

  function clearSession() {
    token.value = null
    user.value = null
    localStorage.removeItem(STORAGE_KEY)
    useFiltersStore().reset()
  }

  return { token, user, isAuthenticated, role, isDirection, roleLabel, lockedFilters, login, logout, clearSession }
})
