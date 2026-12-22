import api from '@/service/api'
import { setSession } from '@/service/authState'
import { loadCurrentUser } from '@/service/authService'

const GIS_SCRIPT_SRC = 'https://accounts.google.com/gsi/client'
let gsiScriptPromise = null

export async function fetchGoogleAuthConfig() {
  try {
    const { data } = await api.get('/auth/google/config')
    const envClientId = String(import.meta.env.VITE_GOOGLE_CLIENT_ID || '').trim()
    const clientId = String(data?.clientId || envClientId || '').trim()
    return {
      enabled: Boolean(data?.enabled && clientId),
      clientId: data?.enabled && clientId ? clientId : null,
    }
  } catch {
    return { enabled: false, clientId: null }
  }
}

export function loadGoogleGsiScript() {
  if (typeof window === 'undefined') return Promise.reject(new Error('No browser window'))
  if (window.google?.accounts?.id) return Promise.resolve(window.google.accounts.id)
  if (gsiScriptPromise) return gsiScriptPromise

  gsiScriptPromise = new Promise((resolve, reject) => {
    const existing = document.querySelector(`script[src="${GIS_SCRIPT_SRC}"]`)
    if (existing) {
      existing.addEventListener('load', () => {
        if (window.google?.accounts?.id) resolve(window.google.accounts.id)
        else reject(new Error('Google Identity Services không khả dụng.'))
      })
      existing.addEventListener('error', () => reject(new Error('Không thể tải Google Identity Services.')))
      return
    }

    const script = document.createElement('script')
    script.src = GIS_SCRIPT_SRC
    script.async = true
    script.defer = true
    script.onload = () => {
      if (window.google?.accounts?.id) resolve(window.google.accounts.id)
      else reject(new Error('Google Identity Services không khả dụng.'))
    }
    script.onerror = () => {
      gsiScriptPromise = null
      reject(new Error('Không thể kết nối đến Google. Vui lòng kiểm tra mạng hoặc dùng tài khoản thường.'))
    }
    document.head.appendChild(script)
  })
  return gsiScriptPromise
}

export async function requestGoogleChallenge() {
  const { data } = await api.post('/auth/google/challenge')
  return data
}

export async function renderOfficialGoogleButton(containerEl, { clientId, nonce, onCredential, text = 'continue_with' }) {
  const gsi = await loadGoogleGsiScript()
  if (!containerEl) return
  containerEl.innerHTML = ''
  const width = Math.max(240, Math.min(400, Math.floor(containerEl.clientWidth || 380)))
  gsi.initialize({
    client_id: clientId,
    nonce,
    callback: (response) => {
      if (response?.credential) {
        onCredential(response.credential)
      }
    },
    ux_mode: 'popup',
    auto_select: false,
    cancel_on_tap_outside: true,
  })
  gsi.renderButton(containerEl, {
    type: 'standard',
    theme: 'outline',
    size: 'large',
    text,
    shape: 'rectangular',
    logo_alignment: 'left',
    locale: 'vi',
    width,
  })
}

export async function signInWithGoogleCredential(credential, nonce) {
  const { data } = await api.post('/auth/google', { credential, nonce })
  if (data?.status === 'AUTHENTICATED' && data?.access_token) {
    setSession(data.access_token, null)
    const user = await loadCurrentUser({ force: true })
    return { status: 'AUTHENTICATED', user }
  }
  return data
}

export async function completeGoogleRegistration(payload) {
  const { data } = await api.post('/auth/google/register', payload)
  setSession(data.access_token, null)
  const user = await loadCurrentUser({ force: true })
  return user
}

export async function confirmGoogleExistingLink(payload) {
  const { data } = await api.post('/auth/google/link/confirm', payload)
  setSession(data.access_token, null)
  const user = await loadCurrentUser({ force: true })
  return user
}

export async function fetchLinkedAccounts() {
  const { data } = await api.get('/auth/linked-accounts')
  return data
}

export async function linkGoogleFromProfile({ credential, nonce, matKhauHienTai }) {
  const { data } = await api.post('/auth/google/link', {
    credential,
    nonce,
    matKhauHienTai: matKhauHienTai || null,
  })
  return data
}

export async function unlinkGoogleFromProfile(matKhauHienTai) {
  const { data } = await api.delete('/auth/google/unlink', {
    data: { matKhauHienTai },
  })
  return data
}

export async function setupPasswordWithGoogle({ credential, nonce, matKhauMoi }) {
  const { data } = await api.post('/auth/password/setup', {
    credential,
    nonce,
    matKhauMoi,
  })
  setSession(data.access_token, null)
  await loadCurrentUser({ force: true })
  return data
}
