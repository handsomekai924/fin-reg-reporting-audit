import { defineStore } from 'pinia'

import { login as loginApi } from '../api/auth'

export const ROLE_LABELS = {
  admin: '管理员',
  reporter: '报送员',
  reviewer: '复核员',
  approver: '审批员',
  auditor: '审计员'
}

export const useUserStore = defineStore('user', {
  state: () => ({
    token: localStorage.getItem('token') || '',
    user: JSON.parse(localStorage.getItem('user') || 'null')
  }),
  getters: {
    role: (state) => state.user?.role || '',
    displayName: (state) => state.user?.display_name || state.user?.username || ''
  },
  actions: {
    async login(username, password) {
      const response = await loginApi({ username, password })
      this.token = response.data.token
      this.user = response.data.user
      localStorage.setItem('token', this.token)
      localStorage.setItem('user', JSON.stringify(this.user))
      return this.user
    },
    logout() {
      this.token = ''
      this.user = null
      localStorage.removeItem('token')
      localStorage.removeItem('user')
    }
  }
})
