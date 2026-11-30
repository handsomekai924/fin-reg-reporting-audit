export default [
  {
    path: 'audit',
    name: 'audit',
    component: () => import('../views/audit/AuditList.vue'),
    meta: {
      title: '审计与追溯',
      roles: ['auditor', 'admin', 'reporter']
    }
  }
]
