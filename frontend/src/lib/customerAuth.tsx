import { useQueryClient } from '@tanstack/react-query'
import { createContext, useContext, useEffect, useState, type ReactNode } from 'react'
import { Navigate, useLocation } from 'react-router-dom'

import { customerLogout, fetchProfile, type CustomerProfile } from '@/api/customerAuth'

import { onSessionLost, tokenStore, type Tokens } from './api'

const tokens = tokenStore('customer')

type Customer = CustomerProfile & { email?: string }

type CustomerAuthState = {
  customer: Customer | null
  loading: boolean
  signIn: (customer: Customer, newTokens: Tokens) => void
  signOut: () => Promise<void>
  updateCustomer: (profile: CustomerProfile) => void
}

const CustomerAuthContext = createContext<CustomerAuthState | null>(null)

export function CustomerAuthProvider({ children }: { children: ReactNode }) {
  const queryClient = useQueryClient()
  const [customer, setCustomer] = useState<Customer | null>(null)
  const [loading, setLoading] = useState(() => tokens.get() !== null)

  useEffect(() => {
    if (tokens.get()) {
      fetchProfile()
        .then(setCustomer)
        .catch(() => setCustomer(null))
        .finally(() => setLoading(false))
    }

    return onSessionLost('customer', () => {
      setCustomer(null)
      queryClient.removeQueries({ queryKey: ['customer'] })
    })
  }, [queryClient])

  const signIn = (next: Customer, newTokens: Tokens) => {
    tokens.set(newTokens)
    setCustomer(next)
    // Fill in the name and phone, which the sign-in response does not carry.
    fetchProfile().then((profile) => setCustomer({ ...next, ...profile })).catch(() => undefined)
  }

  const signOut = async () => {
    const current = tokens.get()

    try {
      if (current) await customerLogout(current.refresh_token)
    } catch {
      // The tokens are dropped locally either way.
    }

    tokens.clear()
    setCustomer(null)
    queryClient.removeQueries({ queryKey: ['customer'] })
  }

  const updateCustomer = (profile: CustomerProfile) => setCustomer((current) => (current ? { ...current, ...profile } : current))

  return <CustomerAuthContext value={{ customer, loading, signIn, signOut, updateCustomer }}>{children}</CustomerAuthContext>
}

export function useCustomer() {
  const context = useContext(CustomerAuthContext)
  if (!context) throw new Error('useCustomer must be used inside CustomerAuthProvider')
  return context
}

/** Sends shoppers who are not signed in to the login page, and back afterwards. */
export function RequireCustomer({ children }: { children: ReactNode }) {
  const { customer, loading } = useCustomer()
  const location = useLocation()

  if (loading) return <p className="text-sm text-slate-500">Loading…</p>

  if (!customer) return <Navigate to="/login" replace state={{ from: location.pathname }} />

  return children
}
