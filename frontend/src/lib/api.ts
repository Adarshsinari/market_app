// The admin portal and the storefront sign in separately, so each keeps its own
// tokens and refreshes them on its own.
export type SessionName = 'admin' | 'customer'

const SESSIONS: Record<SessionName, { storageKey: string; refreshUrl: string; base: string }> = {
  admin: { storageKey: 'market_admin_tokens', refreshUrl: '/api/admin/auth/refresh/', base: '/api/admin' },
  customer: { storageKey: 'market_customer_tokens', refreshUrl: '/api/auth/refresh/', base: '/api/store' },
}

export type Tokens = { access_token: string; refresh_token: string }

// Tokens live in localStorage so a reload keeps the session. Any script on the
// page can read them, so this relies on the app having no XSS holes.
export function tokenStore(session: SessionName) {
  const { storageKey } = SESSIONS[session]

  return {
    get(): Tokens | null {
      try {
        const raw = localStorage.getItem(storageKey)
        return raw ? (JSON.parse(raw) as Tokens) : null
      } catch {
        return null
      }
    },
    set(tokens: Tokens) {
      localStorage.setItem(storageKey, JSON.stringify(tokens))
    },
    clear() {
      localStorage.removeItem(storageKey)
    },
  }
}

const sessionListeners: Record<SessionName, Set<() => void>> = { admin: new Set(), customer: new Set() }

/** Called when the refresh token no longer works and the person must sign in again. */
export function onSessionLost(session: SessionName, listener: () => void) {
  sessionListeners[session].add(listener)
  return () => {
    sessionListeners[session].delete(listener)
  }
}

function sessionLost(session: SessionName) {
  tokenStore(session).clear()
  sessionListeners[session].forEach((listener) => listener())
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
  /** The API to call. Defaults to the session's own API (admin or store). */
  base?: string
  /** Whose tokens to send. Defaults to the admin's. */
  session?: SessionName
  method?: 'GET' | 'POST' | 'PUT' | 'PATCH' | 'DELETE'
  body?: unknown
  query?: Record<string, string | number | undefined>
  /** Set to false for endpoints that are called without signing in. */
  auth?: boolean
}

function send(path: string, options: RequestOptions, accessToken?: string) {
  const base = options.base ?? SESSIONS[options.session ?? 'admin'].base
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

  return fetch(`${base}${path}${query}`, {
    method: options.method ?? 'GET',
    headers,
    body: options.body === undefined ? undefined : isForm ? (options.body as FormData) : JSON.stringify(options.body),
  })
}

const refreshing: Partial<Record<SessionName, Promise<string | null>>> = {}

/** One refresh at a time: a refresh token can be used only once. */
function refreshAccessToken(session: SessionName) {
  refreshing[session] ??= doRefresh(session).finally(() => {
    delete refreshing[session]
  })
  return refreshing[session]!
}

async function doRefresh(session: SessionName) {
  const store = tokenStore(session)
  const tokens = store.get()
  if (!tokens) return null

  const response = await fetch(SESSIONS[session].refreshUrl, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ refresh_token: tokens.refresh_token }),
  })

  if (!response.ok) {
    if (response.status === 400 || response.status === 401) sessionLost(session)
    return null
  }

  const data = (await response.json()) as Tokens
  store.set({ access_token: data.access_token, refresh_token: data.refresh_token })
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
  const session = options.session ?? 'admin'
  const store = tokenStore(session)
  const auth = options.auth !== false
  let response = await send(path, options, auth ? store.get()?.access_token : undefined)

  // The access token lasts minutes. Refresh it once and retry.
  if (response.status === 401 && auth && store.get()) {
    const fresh = await refreshAccessToken(session)

    if (fresh) {
      response = await send(path, options, fresh)
      if (response.status === 401) sessionLost(session)
    }
  }

  return parse<T>(response)
}
