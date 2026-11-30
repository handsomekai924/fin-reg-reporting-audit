import request from './request'

export function listTemplates(params) {
  return request.get('/templates', { params })
}

export function getTemplate(id) {
  return request.get(`/templates/${id}`)
}

export function createTemplate(data) {
  return request.post('/templates', data)
}

export function updateTemplate(id, data) {
  return request.put(`/templates/${id}`, data)
}

export function deleteTemplate(id) {
  return request.delete(`/templates/${id}`)
}

export function publishTemplate(id) {
  return request.post(`/templates/${id}/publish`)
}

export function cloneTemplate(id) {
  return request.post(`/templates/${id}/clone`)
}

export function addItem(templateId, data) {
  return request.post(`/templates/${templateId}/items`, data)
}

export function updateItem(templateId, itemId, data) {
  return request.put(`/templates/${templateId}/items/${itemId}`, data)
}

export function deleteItem(templateId, itemId) {
  return request.delete(`/templates/${templateId}/items/${itemId}`)
}

export function listPeriods(params) {
  return request.get('/periods', { params })
}

export function generatePeriods(templateId, year) {
  return request.post('/periods/generate', { template_id: templateId, year })
}
