import type { AuthResponse, ListResponse, User } from '../types/api'

const TOKEN_KEY = 'kare_ulm_token'

export function getToken(): string | null {
  return localStorage.getItem(TOKEN_KEY)
}

export function setToken(token: string) {
  localStorage.setItem(TOKEN_KEY, token)
}

export function clearToken() {
  localStorage.removeItem(TOKEN_KEY)
}

export class ApiError extends Error {
  status: number
  detail: unknown
  constructor(status: number, message: string, detail?: unknown) {
    super(message)
    this.name = 'ApiError'
    this.status = status
    this.detail = detail
  }
}

function redirectToLogin() {
  if (window.location.pathname !== '/login') {
    window.location.replace('/login')
  }
}

async function parseBody(res: Response): Promise<unknown> {
  const text = await res.text()
  if (!text) return null
  try {
    return JSON.parse(text)
  } catch {
    return text
  }
}

function messageFromDetail(detail: unknown, fallback: string): string {
  if (typeof detail === 'string') return detail
  if (detail && typeof detail === 'object') {
    const d = detail as Record<string, unknown>
    if (typeof d.detail === 'string') return d.detail
    if (typeof d.message === 'string') return d.message
    if (Array.isArray(d.detail)) {
      return d.detail.map((x) => (typeof x === 'object' && x && 'msg' in x ? String((x as { msg: unknown }).msg) : String(x))).join('; ')
    }
  }
  return fallback
}

async function request<T>(path: string, init: RequestInit = {}): Promise<T> {
  const token = getToken()
  const headers = new Headers(init.headers)
  if (token) headers.set('Authorization', `Bearer ${token}`)
  const isForm = typeof FormData !== 'undefined' && init.body instanceof FormData
  if (init.body && !isForm && !headers.has('Content-Type')) headers.set('Content-Type', 'application/json')

  const res = await fetch(path, { ...init, headers })
  const body = await parseBody(res)
  if (res.status === 401 && path !== '/api/auth/login' && path !== '/api/v1/auth/login') {
    clearToken()
    redirectToLogin()
    throw new ApiError(401, messageFromDetail(body, 'Session expired. Please sign in again.'), body)
  }
  if (!res.ok) {
    throw new ApiError(res.status, messageFromDetail(body, `Request failed (${res.status})`), body)
  }
  return body as T
}

export const api = {
  login: (username: string, password: string) =>
    request<AuthResponse>('/api/v1/auth/login', {
      method: 'POST',
      body: JSON.stringify({ username, password }),
    }),
  me: () => request<User>('/api/v1/auth/me'),
  logout: () => request<{ message: string }>('/api/v1/auth/logout', { method: 'POST' }),
  semesterStatus: () => request<import('../types/api').SemesterStatus>('/api/v1/semester/status'),
  get: <T>(path: string) => request<T>(path),
  post: <T>(path: string, body?: unknown) =>
    request<T>(path, { method: 'POST', body: body === undefined ? undefined : JSON.stringify(body) }),
  patch: <T>(path: string, body?: unknown) =>
    request<T>(path, { method: 'PATCH', body: body === undefined ? undefined : JSON.stringify(body) }),
  del: <T>(path: string) => request<T>(path, { method: 'DELETE' }),
  upload: async <T>(path: string, file: File, field = 'file', extra?: Record<string, string>) => {
    const form = new FormData()
    form.append(field, file)
    if (extra) Object.entries(extra).forEach(([k, v]) => form.append(k, v))
    return request<T>(path, { method: 'POST', body: form })
  },
  download: async (path: string, filename: string) => {
    const token = getToken()
    const headers = new Headers()
    if (token) headers.set('Authorization', `Bearer ${token}`)
    const res = await fetch(path, { headers })
    if (res.status === 401) {
      clearToken()
      redirectToLogin()
      throw new ApiError(401, 'Session expired. Please sign in again.')
    }
    if (!res.ok) {
      const body = await parseBody(res)
      throw new ApiError(res.status, messageFromDetail(body, `Download failed (${res.status})`), body)
    }
    const blob = await res.blob()
    const url = URL.createObjectURL(blob)
    const a = document.createElement('a')
    a.href = url
    a.download = filename
    document.body.appendChild(a)
    a.click()
    a.remove()
    URL.revokeObjectURL(url)
  },
}

export function listItems<T>(data: unknown): T[] {
  if (Array.isArray(data)) return data as T[]
  if (data && typeof data === 'object' && Array.isArray((data as ListResponse<T>).items)) {
    return (data as ListResponse<T>).items
  }
  return []
}
