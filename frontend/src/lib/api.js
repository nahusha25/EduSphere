const TOKEN_KEY = 'edu_portal_token'

export function getToken() {
  return localStorage.getItem(TOKEN_KEY) || ''
}

export function setToken(token) {
  if (token) {
    localStorage.setItem(TOKEN_KEY, token)
  } else {
    localStorage.removeItem(TOKEN_KEY)
  }
}

export function clearToken() {
  localStorage.removeItem(TOKEN_KEY)
}

export function resolveFileUrl(url) {
  if (!url) return ''
  if (url.startsWith('/private/files/')) {
    const token = getToken()
    if (!token) return url
    return `/api/method/education.education.portal_api.get_profile_image?token=${encodeURIComponent(token)}&file_url=${encodeURIComponent(url)}`
  }
  return url
}

// These report a 401 to their caller, which decides what to do
const SESSION_METHODS = ['login', 'logout', 'me']

/** The error is the last message; earlier ones are notices raised along the way. */
function lastServerMessage(raw) {
  try {
    const last = JSON.parse(JSON.parse(raw).at(-1))
    const html = new DOMParser().parseFromString(last?.message || '', 'text/html')
    return (html.body.textContent || '').trim()
  } catch {
    return ''
  }
}

/**
 * Call a whitelisted portal_api method using X-Edu-Token and credentials: 'omit'
 * so Frappe Desk (/desk) sid cookies remain completely untouched.
 */
export async function portalCall(method, params = null) {
  const token = getToken()
  const headers = {
    Accept: 'application/json',
    'Content-Type': 'application/json',
  }
  if (token) {
    headers['X-Edu-Token'] = token
  }

  const res = await fetch(`/api/method/education.education.portal_api.${method}`, {
    method: 'POST',
    credentials: 'omit',
    headers,
    body: params ? JSON.stringify(params) : '{}',
  })

  const data = await res.json().catch(() => ({}))
  if (!res.ok || data.exc) {
    const fallback = typeof data.message === 'string' ? data.message : ''
    const msg = lastServerMessage(data._server_messages) || fallback || `Request failed (${res.status})`
    // The session ended while the page was open: return to the sign-in page
    if (res.status === 401 && token && !SESSION_METHODS.includes(method)) {
      clearToken()
      window.location.assign('/edu-portal/login')
    }
    const err = new Error(msg)
    err.status = res.status
    throw err
  }
  return data.message
}
