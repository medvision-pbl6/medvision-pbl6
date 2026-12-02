import { localizeApiErrorMessage } from '../../utils/errorMessages'

function resolveApiBaseUrl(): string {
  if (typeof window !== 'undefined') {
    const { hostname, protocol } = window.location
    const configured = import.meta.env.VITE_API_BASE_URL?.trim()
    let port = '8000'
    if (configured) {
      try {
        const parsed = new URL(configured)
        if (parsed.port) {
          port = parsed.port
        }
      } catch {
        // fallback to default port
      }
    }
    // If browsing on localhost or loopback, always connect to localhost backend
    // to prevent connection timeouts when a stale or unreachable LAN IP is in env.
    if (hostname === 'localhost' || hostname === '127.0.0.1') {
      return `${protocol}//${hostname}:${port}`
    }
    if (configured) {
      try {
        const parsed = new URL(configured)
        // If user is accessing via a LAN IP or domain, but configured is localhost or a different IP address,
        // dynamically route to the current host on configured port so devices on LAN connect reliably.
        if (parsed.hostname !== hostname && (parsed.hostname === 'localhost' || parsed.hostname === '127.0.0.1' || /^(\d{1,3}\.){3}\d{1,3}$/.test(parsed.hostname))) {
          return `${protocol}//${hostname}:${parsed.port || port}`
        }
        return configured
      } catch {
        return `${protocol}//${hostname}:${port}`
      }
    }
    return `${protocol}//${hostname}:${port}`
  }
  return import.meta.env.VITE_API_BASE_URL || 'http://localhost:8000'
}

const baseUrl = resolveApiBaseUrl()
const TAB_USER_KEY = 'medvision.tab-user-id'
const SESSION_NOTICE_KEY = 'medvision.session-notice'
const HAS_SESSION_KEY = 'medvision.has-session'
export const SESSION_ACCOUNT_CHANGED_EVENT = 'medvision:session-account-changed'

const DEFAULT_TIMEOUT_MS = 30_000
const UPLOAD_TIMEOUT_MS = 180_000

export class ApiError extends Error {
  status: number
  code: string
  constructor(status: number, message: string, code = '') {
    super(message)
    this.status = status
    this.code = code
  }
}

export interface CurrentUser {
  id: string; email: string; username?: string | null; display_name: string; is_active: boolean; must_change_password: boolean
  roles: string[]; permissions: string[]
}

interface TokenResponse { access_token: string; user: CurrentUser }
let accessToken: string | null = null
let refreshing: Promise<boolean> | null = null
let sessionAccountChanged = false

function rememberUser(user: CurrentUser) {
  sessionStorage.setItem(TAB_USER_KEY, user.id)
  localStorage.setItem(HAS_SESSION_KEY, '1')
}

function clearRememberedSession() {
  sessionStorage.removeItem(TAB_USER_KEY)
  localStorage.removeItem(HAS_SESSION_KEY)
}

function flagAccountChange() {
  sessionAccountChanged = true
  accessToken = null
  clearRememberedSession()
  sessionStorage.setItem(SESSION_NOTICE_KEY, 'Phiên đăng nhập đã thay đổi do một tài khoản khác được mở trong tab cùng trình duyệt. Vui lòng đăng nhập lại và dùng cửa sổ ẩn danh hoặc hồ sơ trình duyệt riêng cho mỗi vai trò.')
  window.dispatchEvent(new Event(SESSION_ACCOUNT_CHANGED_EVENT))
}

export function takeSessionNotice(): string {
  const notice = sessionStorage.getItem(SESSION_NOTICE_KEY) || ''
  sessionStorage.removeItem(SESSION_NOTICE_KEY)
  return notice
}

async function refreshSession(): Promise<boolean> {
  if (!refreshing) {
    refreshing = fetch(baseUrl + '/api/v1/auth/refresh', {
      method: 'POST',
      credentials: 'include',
      signal: typeof AbortSignal !== 'undefined' && 'timeout' in AbortSignal ? AbortSignal.timeout(DEFAULT_TIMEOUT_MS) : undefined,
    })
      .then(async response => {
        if (!response.ok) {
          accessToken = null
          localStorage.removeItem(HAS_SESSION_KEY)
          return false
        }
        const data: TokenResponse = await response.json()
        const expectedUserId = sessionStorage.getItem(TAB_USER_KEY)
        if (expectedUserId && expectedUserId !== data.user.id) {
          flagAccountChange()
          return false
        }
        accessToken = data.access_token
        rememberUser(data.user)
        return true
      }).catch(() => false).finally(() => { refreshing = null })
  }
  return refreshing
}

export async function api<T>(path: string, options: RequestInit = {}, retry = true, mode: 'json' | 'binary' = 'json'): Promise<T> {
  const headers = new Headers(options.headers)
  if (accessToken) headers.set('Authorization', 'Bearer ' + accessToken)
  const isBinaryPayload = options.body instanceof FormData || options.body instanceof Blob
  if (options.body && !isBinaryPayload) headers.set('Content-Type', 'application/json')
  const timeoutMs = isBinaryPayload || mode === 'binary' ? UPLOAD_TIMEOUT_MS : DEFAULT_TIMEOUT_MS
  const signal =
    options.signal ??
    (typeof AbortSignal !== 'undefined' && 'timeout' in AbortSignal ? AbortSignal.timeout(timeoutMs) : undefined)

  let response: Response
  try {
    response = await fetch(baseUrl + '/api/v1' + path, { ...options, headers, credentials: 'include', signal })
  } catch (err) {
    const isTimeout = err instanceof DOMException && (err.name === 'TimeoutError' || err.name === 'AbortError')
    throw new ApiError(
      0,
      isTimeout
        ? 'Yêu cầu quá thời gian chờ phản hồi từ máy chủ. Vui lòng thử lại.'
        : 'Không thể kết nối đến máy chủ bệnh viện. Vui lòng kiểm tra kết nối mạng và thử lại.',
      isTimeout ? 'REQUEST_TIMEOUT' : 'NETWORK_ERROR'
    )
  }
  if (response.status === 401 && retry && (!path.startsWith('/auth/') || path === '/auth/me')) {
    if (await refreshSession()) return api<T>(path, options, false, mode)
    if (sessionAccountChanged) throw new ApiError(409, 'Phiên đăng nhập đã thay đổi. Vui lòng đăng nhập lại.', 'SESSION_ACCOUNT_CHANGED')
  }
  if (!response.ok) {
    const error = await response.json().catch(() => null)
    const code = error?.error?.code || ''
    const rawMessage = error?.error?.message || 'Request failed'
    throw new ApiError(response.status, localizeApiErrorMessage(code, rawMessage), code)
  }
  if (mode === 'binary') return await response.arrayBuffer() as T
  return response.status === 204 ? undefined as T : response.json()
}

export async function signIn(email: string, password: string): Promise<CurrentUser> {
  sessionAccountChanged = false
  const data = await api<TokenResponse>('/auth/login', { method: 'POST', body: JSON.stringify({ email, password }) })
  accessToken = data.access_token
  rememberUser(data.user)
  return data.user
}
export async function requestPasswordRecovery(identity: string, citizen_id: string, date_of_birth: string): Promise<void> {
  await api('/auth/password-recovery-requests', {
    method: 'POST', body: JSON.stringify({ identity, citizen_id, date_of_birth }),
  })
}
export async function signOut(): Promise<void> {
  try { await api('/auth/logout', { method: 'POST' }) } finally { accessToken = null; clearRememberedSession() }
}
export async function currentUser(): Promise<CurrentUser> {
  const hasStoredHint =
    typeof window !== 'undefined' &&
    (localStorage.getItem(HAS_SESSION_KEY) === '1' || Boolean(sessionStorage.getItem(TAB_USER_KEY)))
  if (!accessToken && !hasStoredHint) {
    throw new ApiError(401, 'Please sign in')
  }
  if (!accessToken && !(await refreshSession())) {
    if (sessionAccountChanged) throw new ApiError(409, 'Phiên đăng nhập đã thay đổi. Vui lòng đăng nhập lại.', 'SESSION_ACCOUNT_CHANGED')
    throw new ApiError(401, 'Please sign in')
  }
  const user = await api<CurrentUser>('/auth/me')
  rememberUser(user)
  return user
}
export const fetchHealth = () => api<{ service: string; version: string; status: string }>('/health')
