export default [
  {
    path: 'reports',
    name: 'reports',
    component: () => import('../views/report/ReportList.vue'),
    meta: {
      title: '监管报表',
      roles: ['reporter', 'admin', 'reviewer', 'approver', 'auditor']
    }
  }
]
