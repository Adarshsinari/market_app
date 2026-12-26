import { useQueryClient } from '@tanstack/react-query'
import { createContext, useContext, useEffect, useState, type ReactNode } from 'react'
import { Navigate, useLocation } from 'react-router-dom'

import { fetchMe, requestLogout, type Admin } from '@/api/auth'

import { onSessionLost, tokenStore, type Tokens } from './api'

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
  const [loading, setLoading] = useState(() => tokenStore.get() !== null)

  useEffect(() => {
    if (tokenStore.get()) {
      fetchMe()
        .then(setAdmin)
        .catch(() => setAdmin(null))
        .finally(() => setLoading(false))
    }

    return onSessionLost(() => {
      setAdmin(null)
      queryClient.clear()
    })
  }, [queryClient])

  const signIn = (next: Admin, tokens: Tokens) => {
    tokenStore.set(tokens)
    setAdmin(next)
  }

  const signOut = async () => {
    const tokens = tokenStore.get()

    try {
      if (tokens) await requestLogout(tokens.refresh_token)
    } catch {
      // The tokens are dropped locally either way.
    }

    tokenStore.clear()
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
