import request from './request'

export function generateReport(data) {
  return request.post('/reports/generate', data)
}

export function listReports(params) {
  return request.get('/reports', { params })
}

export function getReport(id) {
  return request.get(`/reports/${id}`)
}
