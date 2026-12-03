/**
 * Shared course metadata formatting helpers (GĐ5.3).
 * Preserves underlying DB/API enum values (zero impact on TF-IDF Recommendation Engine)
 * while normalizing Vietnamese display across CourseCard, CourseDetail, Catalog, Wishlist, etc.
 */

export const COURSE_LEVEL_OPTIONS = [
  { code: 'BEGINNER', label: 'Cơ bản' },
  { code: 'INTERMEDIATE', label: 'Trung cấp' },
  { code: 'ADVANCED', label: 'Nâng cao' },
  { code: 'ALL_LEVELS', label: 'Mọi trình độ' },
]

const LEVEL_LABELS = {
  BEGINNER: 'Cơ bản',
  'CƠ BẢN': 'Cơ bản',
  INTERMEDIATE: 'Trung cấp',
  'TRUNG CẤP': 'Trung cấp',
  ADVANCED: 'Nâng cao',
  'NÂNG CAO': 'Nâng cao',
  ALL_LEVELS: 'Mọi trình độ',
  'MỌI TRÌNH ĐỘ': 'Mọi trình độ',
  'MỌI CẤP ĐỘ': 'Mọi trình độ',
}

const LEVEL_CODES = {
  BEGINNER: 'BEGINNER',
  'CƠ BẢN': 'BEGINNER',
  INTERMEDIATE: 'INTERMEDIATE',
  'TRUNG CẤP': 'INTERMEDIATE',
  ADVANCED: 'ADVANCED',
  'NÂNG CAO': 'ADVANCED',
  ALL_LEVELS: 'ALL_LEVELS',
  'MỌI TRÌNH ĐỘ': 'ALL_LEVELS',
  'MỌI CẤP ĐỘ': 'ALL_LEVELS',
}

export function normalizeCourseLevel(raw) {
  if (!raw) return ''
  const key = String(raw).trim().toLocaleUpperCase('vi')
  return LEVEL_CODES[key] || String(raw).trim()
}

export function formatCourseLevel(raw) {
  if (!raw) return ''
  const key = String(raw).trim().toLocaleUpperCase('vi')
  return LEVEL_LABELS[key] || String(raw).trim()
}

export function formatDurationMinutes(raw) {
  if (raw === null || raw === undefined || raw === '') return ''
  const str = String(raw).trim()
  if (!str || str === 'Chưa có thông tin') return ''
  if (/^\d+$/.test(str)) {
    const mins = Number(str)
    if (mins <= 0) return ''
    if (mins >= 60) {
      const hours = Math.round((mins / 60) * 10) / 10
      const hoursLabel = Number.isInteger(hours) ? `${hours} giờ` : `${hours.toString().replace('.', ',')} giờ`
      return `${mins} phút (${hoursLabel})`
    }
    return `${mins} phút`
  }
  return str
}
