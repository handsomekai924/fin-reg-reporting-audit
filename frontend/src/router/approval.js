export default [
  {
    path: 'approvals',
    name: 'approvals',
    component: () => import('../views/approval/ApprovalList.vue'),
    meta: {
      title: '审批与报送',
      roles: ['reporter', 'admin', 'reviewer', 'approver', 'auditor']
    }
  }
]
