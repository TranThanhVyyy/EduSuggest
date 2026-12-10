export const COURSE_LEVEL_OPTIONS = [
  { code: 'BEGINNER', label: 'Cơ bản' },
  { code: 'INTERMEDIATE', label: 'Trung cấp' },
  { code: 'ADVANCED', label: 'Nâng cao' },
  { code: 'ALL_LEVELS', label: 'Mọi trình độ' },
]

const LABEL_MAP = {
  BEGINNER: 'Cơ bản',
  INTERMEDIATE: 'Trung cấp',
  ADVANCED: 'Nâng cao',
  ALL_LEVELS: 'Mọi trình độ',
  'CƠ BẢN': 'Cơ bản',
  'TRUNG CẤP': 'Trung cấp',
  'NÂNG CAO': 'Nâng cao',
  'MỌI TRÌNH ĐỘ': 'Mọi trình độ',
}

const CODE_MAP = {
  BEGINNER: 'BEGINNER',
  INTERMEDIATE: 'INTERMEDIATE',
  ADVANCED: 'ADVANCED',
  ALL_LEVELS: 'ALL_LEVELS',
  'CƠ BẢN': 'BEGINNER',
  'TRUNG CẤP': 'INTERMEDIATE',
  'NÂNG CAO': 'ADVANCED',
  'MỌI TRÌNH ĐỘ': 'ALL_LEVELS',
}

export function normalizeCourseLevel(value) {
  const key = String(value || '').trim().toUpperCase()
  return CODE_MAP[key] || ''
}

export function formatCourseLevel(value, fallback = 'Chưa phân loại') {
  const key = String(value || '').trim().toUpperCase()
  return LABEL_MAP[key] || (value ? String(value) : fallback)
}
