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
    let msg = data.message || `Request failed (${res.status})`
    if (data._server_messages) {
      try {
        const parsed = JSON.parse(data._server_messages)
        const first = JSON.parse(parsed[0])
        if (first?.message) msg = first.message
      } catch {
        // fallback to default msg
      }
    }
    const err = new Error(msg)
    err.status = res.status
    throw err
  }
  return data.message
}
