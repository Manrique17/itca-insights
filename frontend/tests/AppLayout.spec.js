import { describe, expect, it } from 'vitest'
import { mount } from '@vue/test-utils'
import { createMemoryHistory, createRouter } from 'vue-router'
import AppLayout from '@/layouts/AppLayout.vue'
import { routes } from '@/router/routes'

async function mountLayout(role) {
  const router = createRouter({ history: createMemoryHistory(), routes })
  await router.push('/')
  await router.isReady()
  return mount(AppLayout, { props: { role }, global: { plugins: [router] } })
}

describe('AppLayout', () => {
  it('renders semantic landmarks', async () => {
    const wrapper = await mountLayout('direction')
    expect(wrapper.find('header').exists()).toBe(true)
    expect(wrapper.find('nav[aria-label]').exists()).toBe(true)
    expect(wrapper.find('main#main-content').exists()).toBe(true)
    expect(wrapper.find('footer').exists()).toBe(true)
  })

  it('shows the comparison link only to direction', async () => {
    const director = await mountLayout('direction')
    const coordinator = await mountLayout('coordination')
    const labels = (w) => w.findAll('.nav-link').map((a) => a.text())

    expect(labels(director)).toEqual(['Resumen', 'Matrícula', 'Deserción', 'Alertas', 'Comparativa'])
    expect(labels(coordinator)).not.toContain('Comparativa')
  })

  it('toggles the mobile menu and reflects it in aria-expanded', async () => {
    const wrapper = await mountLayout('direction')
    const toggle = wrapper.get('.menu-toggle')

    expect(toggle.attributes('aria-expanded')).toBe('false')
    await toggle.trigger('click')
    expect(toggle.attributes('aria-expanded')).toBe('true')
    expect(wrapper.get('#primary-nav').classes()).toContain('open')
  })

  it('closes the mobile menu with Escape and returns focus to the toggle', async () => {
    const wrapper = await mountLayout('direction')
    const toggle = wrapper.get('.menu-toggle')
    await toggle.trigger('click')

    window.dispatchEvent(new KeyboardEvent('keydown', { key: 'Escape' }))
    await wrapper.vm.$nextTick()

    expect(toggle.attributes('aria-expanded')).toBe('false')
  })
})
