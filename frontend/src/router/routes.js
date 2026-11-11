export const routes = [
  {
    path: '/login',
    name: 'login',
    component: () => import('@/views/LoginView.vue'),
    meta: { title: 'Iniciar sesión', layout: 'blank', public: true },
  },
  {
    path: '/',
    name: 'summary',
    component: () => import('@/views/SummaryView.vue'),
    meta: { title: 'Resumen general', nav: 'Resumen' },
  },
  {
    path: '/matricula',
    name: 'enrollment',
    component: () => import('@/views/EnrollmentView.vue'),
    meta: { title: 'Matrícula', nav: 'Matrícula' },
  },
  {
    path: '/desercion',
    name: 'dropout',
    component: () => import('@/views/DropoutView.vue'),
    meta: { title: 'Deserción', nav: 'Deserción' },
  },
  {
    path: '/carreras/:code',
    name: 'career-detail',
    component: () => import('@/views/CareerDetailView.vue'),
    props: true,
    meta: { title: 'Detalle de carrera' },
  },
  {
    path: '/alertas',
    name: 'alerts',
    component: () => import('@/views/AlertsView.vue'),
    meta: { title: 'Alertas', nav: 'Alertas' },
  },
  {
    path: '/comparativa',
    name: 'comparison',
    component: () => import('@/views/ComparisonView.vue'),
    meta: { title: 'Comparativa institucional', nav: 'Comparativa', roles: ['direction'] },
  },
  {
    path: '/:pathMatch(.*)*',
    name: 'not-found',
    component: () => import('@/views/NotFoundView.vue'),
    meta: { title: 'Página no encontrada', public: true },
  },
]
