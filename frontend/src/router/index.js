import { createRouter, createWebHistory } from 'vue-router'

import AppLayout from '../layout/AppLayout.vue'
import Forbidden from '../views/Forbidden.vue'
import LoginView from '../views/login/LoginView.vue'
import { useUserStore } from '../stores/user'

const modules = import.meta.glob(['./*.js', '!./index.js'], { eager: true })
const children = Object.values(modules).flatMap((mod) => mod.default || [])

const routes = [
  {
    path: '/',
    component: AppLayout,
    children
  },
  {
    path: '/login',
    name: 'login',
    component: LoginView,
    meta: { public: true }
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
  const user = useUserStore()
  if (to.name === 'login') {
    return user.token ? { path: '/' } : true
  }
  if (!user.token && !to.meta.public) {
    return { name: 'login', query: { redirect: to.fullPath } }
  }
  const roles = to.meta.roles || []
  if (roles.length && !roles.includes(user.role)) {
    return { name: 'forbidden' }
  }
  return true
})

export default router
