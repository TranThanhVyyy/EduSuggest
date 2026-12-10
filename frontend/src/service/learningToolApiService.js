import api from '@/service/api'

// ---- Public / Learner ----
export async function fetchPublicCourseTools(courseId) {
  const { data } = await api.get(`/courses/${encodeURIComponent(courseId)}/tools`)
  return Array.isArray(data) ? data : []
}

// ---- Expert ----
export async function fetchExpertCourseTools(courseId) {
  const { data } = await api.get(`/expert/courses/${encodeURIComponent(courseId)}/tools`)
  return Array.isArray(data) ? data : []
}

// ---- Provider Tools ----
export async function fetchProviderAvailableTools(q = '') {
  const { data } = await api.get('/provider/learning-tools', { params: q ? { q } : {} })
  return Array.isArray(data) ? data : []
}

export async function fetchProviderCourseTools(courseId) {
  const { data } = await api.get(`/provider/courses/${encodeURIComponent(courseId)}/tools`)
  return Array.isArray(data) ? data : []
}

export async function attachProviderCourseTool(courseId, payload) {
  const { data } = await api.post(`/provider/courses/${encodeURIComponent(courseId)}/tools`, payload)
  return data
}

export async function deleteProviderCourseTool(courseId, linkId) {
  await api.delete(`/provider/courses/${encodeURIComponent(courseId)}/tools/${encodeURIComponent(linkId)}`)
}

// ---- Provider Excel (.xlsx) Import ----
export async function downloadCourseImportTemplate() {
  const response = await api.get('/provider/courses/import/template', { responseType: 'blob' })
  const url = window.URL.createObjectURL(new Blob([response.data]))
  const a = document.createElement('a')
  a.href = url
  a.download = 'EduSuggest-UTE-Course-Import-Template.xlsx'
  document.body.appendChild(a)
  a.click()
  a.remove()
  window.URL.revokeObjectURL(url)
}

export async function validateCourseExcelFile(file) {
  const formData = new FormData()
  formData.append('file', file)
  const { data } = await api.post('/provider/courses/import/validate', formData, {
    headers: { 'Content-Type': 'multipart/form-data' },
  })
  return data
}

export async function commitCourseExcelFile(file, idempotencyKey = '') {
  const formData = new FormData()
  formData.append('file', file)
  if (idempotencyKey) formData.append('idempotencyKey', idempotencyKey)
  const { data } = await api.post('/provider/courses/import/commit', formData, {
    headers: { 'Content-Type': 'multipart/form-data' },
  })
  return data
}

// ---- Admin Tools ----
export async function fetchAdminTools(q = '') {
  const { data } = await api.get('/admin/learning-tools', { params: q ? { q } : {} })
  return Array.isArray(data) ? data : []
}

export async function createAdminTool(payload) {
  const { data } = await api.post('/admin/learning-tools', payload)
  return data
}

export async function updateAdminTool(toolId, payload) {
  const { data } = await api.put(`/admin/learning-tools/${encodeURIComponent(toolId)}`, payload)
  return data
}

export async function updateAdminToolStatus(toolId, trangThai) {
  const { data } = await api.patch(`/admin/learning-tools/${encodeURIComponent(toolId)}/status`, { trangThai })
  return data
}

export async function deleteAdminTool(toolId) {
  await api.delete(`/admin/learning-tools/${encodeURIComponent(toolId)}`)
}

// ---- GĐ7.4 Course Similarity (TF-IDF + Cosine Similarity) ----
export async function checkProviderCourseSimilarity(payload, { signal } = {}) {
  const { data } = await api.post('/provider/courses/check-similarity', payload, { signal })
  return data
}

export async function fetchExpertCourseSimilarity(courseId) {
  const { data } = await api.get(`/expert/courses/${encodeURIComponent(courseId)}/similarity`)
  return data
}
