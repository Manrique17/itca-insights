import { useAuthStore } from '@/stores/auth'

export function installGuards(router) {
  router.beforeEach((to) => {
    const auth = useAuthStore()

    if (to.name === 'login' && auth.isAuthenticated) {
      return { name: 'summary' }
    }
    if (!to.meta.public && !auth.isAuthenticated) {
      return { name: 'login', query: { redirect: to.fullPath } }
    }
    if (to.meta.roles && !to.meta.roles.includes(auth.role)) {
      return { name: 'summary' }
    }
    return true
  })
}
