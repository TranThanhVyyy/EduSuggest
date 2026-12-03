import { reactive } from 'vue'

const TOKEN_KEY = 'edusuggest.accessToken'

function readPersistedToken() {
  try {
    const fromSession = sessionStorage.getItem(TOKEN_KEY)
    if (fromSession) return fromSession
    const fromLocal = localStorage.getItem(TOKEN_KEY)
    if (fromLocal) {
      sessionStorage.setItem(TOKEN_KEY, fromLocal)
      return fromLocal
    }
  } catch {
    // Storage unavailable
  }
  return ''
}

export const authState = reactive({
  accessToken: readPersistedToken(),
  user: null,
})

export function setSession(accessToken, user) {
  authState.accessToken = accessToken
  authState.user = user
  try {
    sessionStorage.setItem(TOKEN_KEY, accessToken)
    localStorage.setItem(TOKEN_KEY, accessToken)
  } catch {
    // Ignore quota/storage errors
  }
}

export function setCurrentUser(user) {
  authState.user = user
}

export function clearSession() {
  authState.accessToken = ''
  authState.user = null
  try {
    sessionStorage.removeItem(TOKEN_KEY)
    localStorage.removeItem(TOKEN_KEY)
  } catch {
    // Ignore storage errors
  }
}
