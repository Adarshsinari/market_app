import { useQueryClient } from '@tanstack/react-query'
import { createContext, useContext, useEffect, useState, type ReactNode } from 'react'
import { Navigate, Outlet, useLocation } from 'react-router-dom'

import { fetchMe, requestLogout, type Admin } from '@/api/auth'

import { onSessionLost, tokenStore, type Tokens } from './api'

const adminTokens = tokenStore('admin')

type AuthState = {
  admin: Admin | null
  loading: boolean
  signIn: (admin: Admin, tokens: Tokens) => void
  signOut: () => Promise<void>
}

const AuthContext = createContext<AuthState | null>(null)

export function AuthProvider({ children }: { children: ReactNode }) {
  const queryClient = useQueryClient()
  const [admin, setAdmin] = useState<Admin | null>(null)
  const [loading, setLoading] = useState(() => adminTokens.get() !== null)

  useEffect(() => {
    if (adminTokens.get()) {
      fetchMe()
        .then(setAdmin)
        .catch(() => setAdmin(null))
        .finally(() => setLoading(false))
    }

    return onSessionLost('admin', () => {
      setAdmin(null)
      queryClient.clear()
    })
  }, [queryClient])

  const signIn = (next: Admin, tokens: Tokens) => {
    adminTokens.set(tokens)
    setAdmin(next)
  }

  const signOut = async () => {
    const tokens = adminTokens.get()

    try {
      if (tokens) await requestLogout(tokens.refresh_token)
    } catch {
      // The tokens are dropped locally either way.
    }

    adminTokens.clear()
    setAdmin(null)
    queryClient.clear()
  }

  return <AuthContext value={{ admin, loading, signIn, signOut }}>{children}</AuthContext>
}

export function useAuth() {
  const context = useContext(AuthContext)
  if (!context) throw new Error('useAuth must be used inside AuthProvider')
  return context
}

export function RequireAuth({ children }: { children: ReactNode }) {
  const { admin, loading } = useAuth()
  const location = useLocation()

  if (loading) return <p className="p-8 text-sm text-slate-600">Loading…</p>

  if (!admin) return <Navigate to="/admin/login" replace state={{ from: location.pathname }} />

  return children
}

/** Starts the admin session only on admin routes, so shoppers never call the admin API. */
export function AdminAuthLayout() {
  return (
    <AuthProvider>
      <Outlet />
    </AuthProvider>
  )
}

/** Keeps an account out of the screens of the other role. */
export function RequireRole({ role, children }: { role: Admin['role']; children: ReactNode }) {
  const { admin } = useAuth()

  if (admin?.role !== role) return <Navigate to="/admin" replace />

  return children
}

/** The first screen after sign in depends on the role. */
export function AdminHome() {
  const { admin } = useAuth()

  return <Navigate to={admin?.role === 'SUPER_USER' ? 'clients' : 'products'} replace />
}
