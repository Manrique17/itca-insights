import { beforeEach, describe, expect, it, vi } from 'vitest'
import { flushPromises, mount } from '@vue/test-utils'
import { createPinia, setActivePinia } from 'pinia'
import { createMemoryHistory, createRouter } from 'vue-router'
import LoginView from '@/views/LoginView.vue'
import { routes } from '@/router/routes'
import { useAuthStore } from '@/stores/auth'

async function mountLogin() {
  const pinia = createPinia()
  setActivePinia(pinia)
  const router = createRouter({ history: createMemoryHistory(), routes })
  await router.push('/login?redirect=/desercion')
  const wrapper = mount(LoginView, { global: { plugins: [pinia, router] } })
  return { wrapper, router, auth: useAuthStore() }
}

beforeEach(() => localStorage.clear())

describe('LoginView', () => {
  it('labels every field for assistive technology', async () => {
    const { wrapper } = await mountLogin()

    for (const id of ['email', 'password']) {
      expect(wrapper.find(`label[for="${id}"]`).exists()).toBe(true)
      expect(wrapper.find(`input#${id}`).attributes('required')).toBeDefined()
    }
    expect(wrapper.find('input#email').attributes('autocomplete')).toBe('username')
    expect(wrapper.find('input#password').attributes('autocomplete')).toBe('current-password')
  })

  it('announces failed logins and marks the fields invalid', async () => {
    const { wrapper, auth } = await mountLogin()
    auth.login = vi.fn().mockRejectedValue({ userMessage: 'Correo o contraseña incorrectos.' })

    await wrapper.find('input#email').setValue('x@itca.edu.sv')
    await wrapper.find('input#password').setValue('mala')
    await wrapper.find('form').trigger('submit')
    await flushPromises()

    const alert = wrapper.get('[role="alert"]')
    expect(alert.text()).toBe('Correo o contraseña incorrectos.')
    expect(wrapper.find('input#password').attributes('aria-invalid')).toBe('true')
    expect(wrapper.find('input#password').attributes('aria-describedby')).toBe('login-error')
  })

  it('goes to the remembered destination after signing in', async () => {
    const { wrapper, router, auth } = await mountLogin()
    auth.login = vi.fn().mockResolvedValue()

    await wrapper.find('input#email').setValue('direccion@itca.edu.sv')
    await wrapper.find('input#password').setValue('Itca2026!')
    await wrapper.find('form').trigger('submit')
    await flushPromises()

    expect(auth.login).toHaveBeenCalledWith('direccion@itca.edu.sv', 'Itca2026!')
    await vi.waitFor(() => expect(router.currentRoute.value.fullPath).toBe('/desercion'), { timeout: 5000 })
  })
})
