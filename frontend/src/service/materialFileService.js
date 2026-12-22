import api from './api'

export function isProtectedMaterialUrl(value) {
  return /^\/api\/materials\/\d+\/file(?:\?|$)/.test(String(value || ''))
}
function apiRelativePath(value) {
  return String(value).replace(/^\/api/, '')
}

function contentDispositionFilename(headerValue, fallback) {
  const encoded = /filename\*=UTF-8''([^;]+)/i.exec(headerValue || '')
  if (encoded?.[1]) {
    try { return decodeURIComponent(encoded[1]) } catch { /* use fallback */ }
  }
  const simple = /filename="?([^";]+)"?/i.exec(headerValue || '')
  return simple?.[1] || fallback
}

function escapeHtml(str) {
  return String(str || '')
    .replace(/&/g, '&amp;')
    .replace(/</g, '&lt;')
    .replace(/>/g, '&gt;')
    .replace(/"/g, '&quot;')
}

function buildTextPreviewHtml(title, text) {
  const safeTitle = escapeHtml(title || 'Tài liệu học tập')
  const safeBody = escapeHtml(text)
  return `<!doctype html>
<html lang="vi">
<head>
  <meta charset="utf-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1" />
  <title>${safeTitle} — EduSuggest-UTE</title>
  <style>
    body { margin: 0; padding: 32px 20px; background: #f8fafc; color: #0f172a; font-family: "Segoe UI", system-ui, -apple-system, sans-serif; }
    main { max-width: 880px; margin: 0 auto; background: #ffffff; border: 1px solid #e2e8f0; border-radius: 14px; padding: 28px 32px; box-shadow: 0 2px 10px rgba(15,23,42,.04); }
    h1 { margin: 0 0 16px; font-size: 18px; color: #112233; border-bottom: 1px solid #e2e8f0; padding-bottom: 12px; }
    pre { margin: 0; white-space: pre-wrap; word-break: break-word; font-family: ui-monospace, "Cascadia Code", Consolas, monospace; font-size: 14px; line-height: 1.7; color: #1e293b; }
  </style>
</head>
<body>
  <main>
    <h1>${safeTitle}</h1>
    <pre>${safeBody}</pre>
  </main>
</body>
</html>`
}

export async function openMaterialFile({ id, fileUrl, title }, { download = false } = {}) {
  if (!fileUrl) throw new Error('Tài liệu chưa có tệp đính kèm.')
  if (!isProtectedMaterialUrl(fileUrl)) {
    window.open(fileUrl, '_blank', 'noopener,noreferrer')
    return
  }

  const previewWindow = download ? null : window.open('about:blank', '_blank')
  if (previewWindow) previewWindow.opener = null
  try {
    const { data, headers } = await api.get(apiRelativePath(fileUrl), {
      params: download ? { download: true } : undefined,
      responseType: 'blob',
    })
    const rawContentType = String(headers['content-type'] || data?.type || '')
    const isText = /^text\//i.test(rawContentType)
    let blob = data
    if (isText) {
      const decodedText = await data.text()
      if (download) {
        const baseType = rawContentType.split(';')[0].trim() || 'text/plain'
        blob = new Blob(['\uFEFF', decodedText], { type: `${baseType}; charset=utf-8` })
      } else {
        const html = buildTextPreviewHtml(title || contentDispositionFilename(headers['content-disposition'], `Tài liệu #${id}`), decodedText)
        blob = new Blob([html], { type: 'text/html; charset=utf-8' })
      }
    }
    const blobUrl = URL.createObjectURL(blob)
    if (download) {
      const link = document.createElement('a')
      link.href = blobUrl
      link.download = contentDispositionFilename(headers['content-disposition'], title || `material-${id}`)
      document.body.appendChild(link)
      link.click()
      link.remove()
    } else if (previewWindow) {
      previewWindow.location.replace(blobUrl)
    } else {
      window.open(blobUrl, '_blank', 'noopener,noreferrer')
    }
    window.setTimeout(() => URL.revokeObjectURL(blobUrl), 60_000)
  } catch (error) {
    previewWindow?.close()
    throw error
  }
}
