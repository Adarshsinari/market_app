const BASE = '/api/admin'
const STORAGE_KEY = 'market_admin_tokens'

export type Tokens = { access_token: string; refresh_token: string }

// Tokens live in localStorage so a reload keeps the session. Any script on the
// page can read them, so this relies on the app having no XSS holes.
export const tokenStore = {
  get(): Tokens | null {
    try {
      const raw = localStorage.getItem(STORAGE_KEY)
      return raw ? (JSON.parse(raw) as Tokens) : null
    } catch {
      return null
    }
  },
  set(tokens: Tokens) {
    localStorage.setItem(STORAGE_KEY, JSON.stringify(tokens))
  },
  clear() {
    localStorage.removeItem(STORAGE_KEY)
  },
}

const sessionListeners = new Set<() => void>()

/** Called when the refresh token no longer works and the admin must sign in again. */
export function onSessionLost(listener: () => void) {
  sessionListeners.add(listener)
  return () => {
    sessionListeners.delete(listener)
  }
}

function sessionLost() {
  tokenStore.clear()
  sessionListeners.forEach((listener) => listener())
}

export class ApiError extends Error {
  status: number
  /** Messages by field path, e.g. "sku" or "variants.1.sku". */
  fieldErrors: Record<string, string>

  constructor(status: number, message: string, fieldErrors: Record<string, string> = {}) {
    super(message)
    this.name = 'ApiError'
    this.status = status
    this.fieldErrors = fieldErrors
  }
}

function flatten(value: unknown, path: string, out: Record<string, string>) {
  if (typeof value === 'string') {
    out[path] = value
  } else if (Array.isArray(value)) {
    out[path] = value.filter((item) => typeof item === 'string').join(' ')
  } else if (value && typeof value === 'object') {
    for (const [key, child] of Object.entries(value)) {
      flatten(child, path ? `${path}.${key}` : key, out)
    }
  }
}

function toApiError(status: number, body: unknown) {
  const fieldErrors: Record<string, string> = {}
  let message = ''

  if (body && typeof body === 'object') {
    for (const [key, value] of Object.entries(body)) {
      if (key === 'message' || key === 'detail') {
        const text = Array.isArray(value) ? value.join(' ') : value
        if (typeof text === 'string') message = text
      } else {
        flatten(value, key, fieldErrors)
      }
    }
  }

  if (!message) {
    message = Object.values(fieldErrors)[0] ?? `Request failed (${status}).`
  }

  return new ApiError(status, message, fieldErrors)
}

type RequestOptions = {
  /** The API to call. Defaults to the admin API. */
  base?: string
  method?: 'GET' | 'POST' | 'PATCH' | 'DELETE'
  body?: unknown
  query?: Record<string, string | number | undefined>
  /** Set to false for endpoints that are called without signing in. */
  auth?: boolean
}

function send(path: string, options: RequestOptions, accessToken?: string) {
  const params = new URLSearchParams()
  for (const [key, value] of Object.entries(options.query ?? {})) {
    if (value !== undefined && value !== '') params.set(key, String(value))
  }
  const query = params.size ? `?${params}` : ''

  const headers: Record<string, string> = {}
  // FormData (file uploads) sets its own Content-Type, with the boundary.
  const isForm = options.body instanceof FormData
  if (options.body !== undefined && !isForm) headers['Content-Type'] = 'application/json'
  if (accessToken) headers.Authorization = `Bearer ${accessToken}`

  return fetch(`${options.base ?? BASE}${path}${query}`, {
    method: options.method ?? 'GET',
    headers,
    body: options.body === undefined ? undefined : isForm ? (options.body as FormData) : JSON.stringify(options.body),
  })
}

let refreshing: Promise<string | null> | null = null

/** One refresh at a time: a refresh token can be used only once. */
function refreshAccessToken() {
  refreshing ??= doRefresh().finally(() => {
    refreshing = null
  })
  return refreshing
}

async function doRefresh() {
  const tokens = tokenStore.get()
  if (!tokens) return null

  const response = await send(
    '/auth/refresh/',
    { method: 'POST', body: { refresh_token: tokens.refresh_token } },
  )

  if (!response.ok) {
    if (response.status === 400 || response.status === 401) sessionLost()
    return null
  }

  const data = (await response.json()) as Tokens
  tokenStore.set({ access_token: data.access_token, refresh_token: data.refresh_token })
  return data.access_token
}

async function parse<T>(response: Response): Promise<T> {
  const text = await response.text()
  let body: unknown = null

  try {
    body = text ? JSON.parse(text) : null
  } catch {
    body = null
  }

  if (!response.ok) throw toApiError(response.status, body)

  return body as T
}

export async function request<T>(path: string, options: RequestOptions = {}): Promise<T> {
  const auth = options.auth !== false
  let response = await send(path, options, auth ? tokenStore.get()?.access_token : undefined)

  // The access token lasts minutes. Refresh it once and retry.
  if (response.status === 401 && auth && tokenStore.get()) {
    const fresh = await refreshAccessToken()

    if (fresh) {
      response = await send(path, options, fresh)
      if (response.status === 401) sessionLost()
    }
  }

  return parse<T>(response)
}
