import { createRouter, createWebHistory } from 'vue-router'

import AppLayout from '../layout/AppLayout.vue'
import Forbidden from '../views/Forbidden.vue'
import { useUserStore } from '../stores/user'

const modules = import.meta.glob('./modules/*.js', { eager: true })
const children = Object.values(modules).flatMap((mod) => mod.default || [])

const routes = [
  {
    path: '/',
    component: AppLayout,
    meta: { public: true },
    children
  },
  {
    path: '/403',
    name: 'forbidden',
    component: Forbidden,
    meta: { public: true }
  },
  {
    path: '/:pathMatch(.*)*',
    redirect: '/403'
  }
]

const router = createRouter({
  history: createWebHistory(),
  routes
})

router.beforeEach((to) => {
  if (to.meta.public) {
    return true
  }
  const roles = to.meta.roles || []
  const user = useUserStore()
  if (!roles.length || !roles.includes(user.role)) {
    return { name: 'forbidden' }
  }
  return true
})

export default router
