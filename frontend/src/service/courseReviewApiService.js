import api from '@/service/api'

export async function fetchPublicCourseReviews(courseId, params = {}) {
  const { data } = await api.get(`/courses/${encodeURIComponent(courseId)}/reviews`, { params })
  return data
}

export async function fetchMyCourseReviewEligibility(courseId) {
  const { data } = await api.get(`/courses/${encodeURIComponent(courseId)}/reviews/me`)
  return data
}

export async function upsertMyCourseReview(courseId, payload) {
  const { data } = await api.put(`/courses/${encodeURIComponent(courseId)}/reviews/me`, payload)
  return data
}

export async function removeMyCourseReview(courseId) {
  const { data } = await api.delete(`/courses/${encodeURIComponent(courseId)}/reviews/me`)
  return data
}

export async function fetchProviderCourseReviews(params = {}) {
  const { data } = await api.get('/provider/course-reviews', { params })
  return data
}

export async function replyProviderCourseReview(reviewId, phanHoiNhaPhatTrien) {
  const { data } = await api.put(`/provider/course-reviews/${reviewId}/reply`, {
    phanHoiNhaPhatTrien,
  })
  return data
}

export async function deleteProviderCourseReviewReply(reviewId) {
  const { data } = await api.delete(`/provider/course-reviews/${reviewId}/reply`)
  return data
}

export async function fetchAdminCourseReviews(params = {}) {
  const { data } = await api.get('/admin/course-reviews', { params })
  return data
}

export async function hideAdminCourseReview(reviewId, lyDoAn) {
  const { data } = await api.patch(`/admin/course-reviews/${reviewId}/hide`, { lyDoAn })
  return data
}

export async function restoreAdminCourseReview(reviewId) {
  const { data } = await api.patch(`/admin/course-reviews/${reviewId}/restore`)
  return data
}
