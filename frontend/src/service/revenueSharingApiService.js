import api from '@/service/api'

export async function fetchExpertCommissionSummary(params = {}) {
  const { data } = await api.get('/expert/commissions/summary', { params })
  return data
}

export async function fetchExpertCommissionByCourse(params = {}) {
  const { data } = await api.get('/expert/commissions/by-course', { params })
  return data
}

export async function fetchExpertCommissionLedger(params = {}) {
  const { data } = await api.get('/expert/commissions/ledger', { params })
  return data
}

export async function fetchAdminRevenuePolicies() {
  const { data } = await api.get('/admin/revenue/policies')
  return data
}

export async function createAdminRevenuePolicy(payload) {
  const { data } = await api.post('/admin/revenue/policies', payload)
  return data
}

export async function activateAdminRevenuePolicy(policyId) {
  const { data } = await api.patch(`/admin/revenue/policies/${policyId}/activate`)
  return data
}

export async function fetchAdminRevenueReconciliation(params = {}) {
  const { data } = await api.get('/admin/revenue/reconciliation', { params })
  return data
}
