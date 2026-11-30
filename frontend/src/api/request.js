import axios from 'axios'

import { useUserStore } from '../stores/user'

const request = axios.create({
  baseURL: '/api/v1',
  timeout: 15000
})

request.interceptors.request.use((config) => {
  const user = useUserStore()
  config.headers['X-Role'] = user.role
  return config
})

request.interceptors.response.use(
  (response) => response.data,
  (error) => {
    const body = error.response?.data
    return Promise.reject({
      code: body?.code || 50000,
      message: body?.message || error.message
    })
  }
)

export default request
