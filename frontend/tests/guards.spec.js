import { beforeEach, describe, expect, it } from 'vitest'
import { createPinia, setActivePinia } from 'pinia'
import { createMemoryHistory, createRouter } from 'vue-router'
import { routes } from '@/router/routes'
import { installGuards } from '@/router/guards'
import { useAuthStore } from '@/stores/auth'

function makeRouter() {
  const router = createRouter({ history: createMemoryHistory(), routes })
  installGuards(router)
  return router
}

function signIn(role) {
  const auth = useAuthStore()
  auth.token = 'abc'
  auth.user = { id: 1, name: 'Usuario', role, scope: null }
}

beforeEach(() => {
  localStorage.clear()
  setActivePinia(createPinia())
})

describe('route guards', () => {
  it('sends anonymous users to login and remembers the destination', async () => {
    const router = makeRouter()
    await router.push('/desercion')

    expect(router.currentRoute.value.name).toBe('login')
    expect(router.currentRoute.value.query.redirect).toBe('/desercion')
  })

  it('lets authenticated users through', async () => {
    signIn('coordination')
    const router = makeRouter()
    await router.push('/desercion')

    expect(router.currentRoute.value.name).toBe('dropout')
  })

  it('keeps coordination out of the institutional comparison', async () => {
    signIn('coordination')
    const router = makeRouter()
    await router.push('/comparativa')

    expect(router.currentRoute.value.name).toBe('summary')
  })

  it('allows direction into the institutional comparison', async () => {
    signIn('direction')
    const router = makeRouter()
    await router.push('/comparativa')

    expect(router.currentRoute.value.name).toBe('comparison')
  })

  it('skips the login page when already signed in', async () => {
    signIn('direction')
    const router = makeRouter()
    await router.push('/login')

    expect(router.currentRoute.value.name).toBe('summary')
  })
})
