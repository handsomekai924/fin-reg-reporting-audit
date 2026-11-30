export default [
  {
    path: 'rules',
    name: 'rules',
    component: () => import('../views/rule/RuleList.vue'),
    meta: { title: '校验规则', roles: ['reporter', 'admin'] }
  },
  {
    path: 'validation',
    name: 'validation',
    component: () => import('../views/rule/ValidationList.vue'),
    meta: {
      title: '校验与整改',
      roles: ['reporter', 'admin', 'reviewer', 'auditor']
    }
  }
]
