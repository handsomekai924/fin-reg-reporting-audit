import request from './request'

export function listRules() {
  return request.get('/rules')
}

export function createRule(data) {
  return request.post('/rules', data)
}

export function updateRule(id, data) {
  return request.put(`/rules/${id}`, data)
}

export function deleteRule(id) {
  return request.delete(`/rules/${id}`)
}

export function validateReport(instanceId) {
  return request.post(`/reports/${instanceId}/validate`)
}

export function getValidation(instanceId) {
  return request.get(`/reports/${instanceId}/validation`)
}

export function createTask(issueId, data) {
  return request.post(`/issues/${issueId}/tasks`, data)
}

export function listTasks(params) {
  return request.get('/tasks', { params })
}

export function updateTask(id, data) {
  return request.patch(`/tasks/${id}`, data)
}
