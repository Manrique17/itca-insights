import { describe, expect, it } from 'vitest'
import { createMemoryHistory, createRouter } from 'vue-router'
import { routes } from '@/router/routes'

function makeRouter() {
  return createRouter({ history: createMemoryHistory(), routes })
}

describe('router', () => {
  it('defines the portal routes with Spanish paths', () => {
    const paths = Object.fromEntries(routes.map((r) => [r.name, r.path]))
    expect(paths).toMatchObject({
      login: '/login',
      summary: '/',
      enrollment: '/matricula',
      dropout: '/desercion',
      'career-detail': '/carreras/:code',
      alerts: '/alertas',
      comparison: '/comparativa',
    })
  })

  it('passes the dynamic career code as a prop', async () => {
    const router = makeRouter()
    await router.push('/carreras/TDS')
    const match = router.currentRoute.value
    expect(match.name).toBe('career-detail')
    expect(match.params.code).toBe('TDS')
    expect(match.matched[0].props.default).toBe(true)
  })

  it('restricts the institutional comparison to direction', () => {
    const comparison = routes.find((r) => r.name === 'comparison')
    expect(comparison.meta.roles).toEqual(['direction'])
  })

  it('falls back to the not-found view for unknown paths', async () => {
    const router = makeRouter()
    await router.push('/no-existe')
    expect(router.currentRoute.value.name).toBe('not-found')
  })
})
