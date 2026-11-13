import { createRouter, createWebHistory } from 'vue-router'
import { installGuards } from './guards'
import { routes } from './routes'

const router = createRouter({
  history: createWebHistory(),
  routes,
  scrollBehavior: () => ({ top: 0 }),
})

installGuards(router)

router.afterEach((to) => {
  document.title = to.meta.title ? `${to.meta.title} | ITCA Insights` : 'ITCA Insights'
})

export default router
