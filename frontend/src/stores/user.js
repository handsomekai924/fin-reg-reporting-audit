import { defineStore } from 'pinia'

export const ROLES = [
  { value: 'admin', label: '管理员' },
  { value: 'reporter', label: '报送员' },
  { value: 'reviewer', label: '复核员' },
  { value: 'approver', label: '审批员' },
  { value: 'auditor', label: '审计员' }
]

export const useUserStore = defineStore('user', {
  state: () => ({
    role: localStorage.getItem('role') || 'admin'
  }),
  actions: {
    setRole(role) {
      this.role = role
      localStorage.setItem('role', role)
    }
  }
})
