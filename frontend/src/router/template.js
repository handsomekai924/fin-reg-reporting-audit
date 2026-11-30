export default [
  {
    path: 'templates',
    name: 'templates',
    component: () => import('../views/template/TemplateList.vue'),
    meta: { title: '报送模板', roles: ['reporter', 'admin'] }
  },
  {
    path: 'periods',
    name: 'periods',
    component: () => import('../views/template/PeriodList.vue'),
    meta: { title: '报送周期', roles: ['reporter', 'admin'] }
  }
]
