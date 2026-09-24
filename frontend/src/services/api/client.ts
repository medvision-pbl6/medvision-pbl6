const baseUrl = import.meta.env.VITE_API_BASE_URL || 'http://localhost:8000'

export class ApiError extends Error {
  constructor(public status: number, message: string, public code = '') { super(message) }
}

export interface CurrentUser {
  id: string; email: string; display_name: string; is_active: boolean; must_change_password: boolean
  roles: string[]; permissions: string[]
}

interface TokenResponse { access_token: string; user: CurrentUser }
let accessToken: string | null = null
let refreshing: Promise<boolean> | null = null

async function refreshSession(): Promise<boolean> {
  if (!refreshing) {
    refreshing = fetch(baseUrl + '/api/v1/auth/refresh', { method: 'POST', credentials: 'include' })
      .then(async response => {
        if (!response.ok) { accessToken = null; return false }
        const data: TokenResponse = await response.json()
        accessToken = data.access_token
        return true
      }).catch(() => false).finally(() => { refreshing = null })
  }
  return refreshing
}

export async function api<T>(path: string, options: RequestInit = {}, retry = true, mode: 'json' | 'binary' = 'json'): Promise<T> {
  const headers = new Headers(options.headers)
  if (accessToken) headers.set('Authorization', 'Bearer ' + accessToken)
  if (options.body && !(options.body instanceof FormData) && !(options.body instanceof Blob)) headers.set('Content-Type', 'application/json')
  const response = await fetch(baseUrl + '/api/v1' + path, { ...options, headers, credentials: 'include' })
  if (response.status === 401 && retry && (!path.startsWith('/auth/') || path === '/auth/me')) {
    if (await refreshSession()) return api<T>(path, options, false, mode)
  }
  if (!response.ok) {
    const error = await response.json().catch(() => null)
    throw new ApiError(response.status, error?.error?.message || 'Request failed', error?.error?.code || '')
  }
  if (mode === 'binary') return await response.arrayBuffer() as T
  return response.status === 204 ? undefined as T : response.json()
}

export async function signIn(email: string, password: string): Promise<CurrentUser> {
  const data = await api<TokenResponse>('/auth/login', { method: 'POST', body: JSON.stringify({ email, password }) })
  accessToken = data.access_token
  return data.user
}
export async function signOut(): Promise<void> {
  try { await api('/auth/logout', { method: 'POST' }) } finally { accessToken = null }
}
export async function currentUser(): Promise<CurrentUser> {
  if (!accessToken && !(await refreshSession())) throw new ApiError(401, 'Please sign in')
  return api<CurrentUser>('/auth/me')
}
export const fetchHealth = () => api<{ service: string; version: string; status: string }>('/health')
