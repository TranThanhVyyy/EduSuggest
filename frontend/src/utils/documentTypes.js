export const DOCUMENT_TYPE_LABELS = {
  DOCUMENT: 'Tài liệu đọc',
  SLIDE: 'Bài trình chiếu',
  CODE: 'Mã nguồn',
  EXERCISE: 'Bài tập',
  REFERENCE: 'Tài liệu tham khảo',
  VIDEO: 'Video',
}

export function formatDocumentTypeLabel(type) {
  const key = String(type || 'DOCUMENT').trim().toUpperCase()
  return DOCUMENT_TYPE_LABELS[key] || 'Tài liệu đọc'
}
