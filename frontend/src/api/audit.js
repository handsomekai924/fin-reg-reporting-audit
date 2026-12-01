import request from './request'

export function listLogs(params) {
  return request.get('/audit/logs', { params })
}

export function getProvenance(instanceId, itemCode) {
  return request.get(`/reports/${instanceId}/provenance`, {
    params: { item_code: itemCode }
  })
}

export function downloadReport(instanceId) {
  return request.get(`/reports/${instanceId}/export`, { responseType: 'blob' })
}
