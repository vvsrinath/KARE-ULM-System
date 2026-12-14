const API = (import.meta as any).env?.VITE_API_URL ?? 'http://127.0.0.1:3001'

export async function api(path: string, init: RequestInit = {}) {
  const res = await fetch(`${API}${path}`, {
    credentials: 'include',
    headers: { 'Content-Type': 'application/json', ...(init.headers ?? {}) },
    ...init
  })
  const text = await res.text()
  const data = text ? JSON.parse(text) : undefined
  if (!res.ok) throw new Error(data?.error?.message || data?.message || `Request failed (${res.status})`)
  return data
}
