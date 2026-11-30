import request from './request'

export function createVersion(instanceId) {
  return request.post(`/reports/${instanceId}/versions`)
}

export function listVersions(instanceId) {
  return request.get(`/reports/${instanceId}/versions`)
}

export function submitReview(versionId, comment) {
  return request.post(`/versions/${versionId}/review`, { comment })
}

export function approveVersion(versionId, comment) {
  return request.post(`/versions/${versionId}/approve`, { comment })
}

export function rejectVersion(versionId, comment) {
  return request.post(`/versions/${versionId}/reject`, { comment })
}

export function submitVersion(versionId) {
  return request.post('/submissions', { version_id: versionId })
}

export function listReceipts() {
  return request.get('/receipts')
}
