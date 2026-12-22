import api from '@/service/api'

export function extractApiError(error, fallback = 'Không thể kết nối máy chủ. Vui lòng thử lại.') {
  const detail = error?.response?.data?.detail
  if (typeof detail === 'string' && detail.trim()) return detail
  if (Array.isArray(detail) && detail.length > 0) {
    const first = detail[0]
    if (typeof first === 'string') return first
    if (first?.msg) return first.msg
  }
  return error?.message || fallback
}

export async function fetchNotifications({ isRead = null, limit = 20, offset = 0, source = '' } = {}) {
  const params = { limit, offset }
  if (source) params.source = source
  if (isRead !== null && isRead !== undefined) {
    params.is_read = isRead
  }
  const { data } = await api.get('/notifications', { params })
  if (!source || data?.source === source) return data

  // Older servers ignore source. Filter their complete result before slicing.
  const matchesSource = ({ loaiThongBao }) => {
    const provider = loaiThongBao === 'PROVIDER_APPLICATION_SUBMITTED'
    const expert = loaiThongBao === 'EXPERT_PROFILE_SUBMITTED'
    if (source === 'provider') return provider
    if (source === 'expert') return expert
    return !provider && !expert
  }
  const matches = []
  const batchSize = 100
  let readOffset = 0
  let total = 0
  do {
    const { data: batch } = await api.get('/notifications', {
      params: { ...params, source: undefined, limit: batchSize, offset: readOffset },
    })
    const items = batch?.items || []
    matches.push(...items.filter(matchesSource))
    readOffset += items.length
    total = Number(batch?.total || 0)
    if (!items.length) break
  } while (readOffset < total)
  return { ...data, items: matches.slice(offset, offset + limit), total: matches.length }
}

export async function fetchUnreadNotificationCount() {
  const { data } = await api.get('/notifications/unread-count')
  return Number(data?.unreadCount || 0)
}

export async function markNotificationRead(notificationId) {
  const { data } = await api.post(`/notifications/${notificationId}/read`)
  return data
}

export async function markAllNotificationsRead() {
  const { data } = await api.post('/notifications/read-all')
  return Number(data?.updatedCount || 0)
}
