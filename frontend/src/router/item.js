export default [
  {
    path: 'items',
    name: 'items',
    component: () => import('../views/item/ItemList.vue'),
    meta: { title: '数据项口径库', roles: ['reporter', 'admin'] }
  }
]
