import { useMutation } from '@tanstack/react-query'
import { useState, type FormEvent } from 'react'
import { Navigate, useLocation, useNavigate } from 'react-router-dom'

import { sendOtp, verifyOtp } from '@/api/auth'
import { Field, FormError } from '@/components/Field'
import { Button } from '@/components/ui/button'
import { Input } from '@/components/ui/input'
import { ApiError } from '@/lib/api'
import { useAuth } from '@/lib/auth'

export function LoginPage() {
  const { admin, signIn } = useAuth()
  const navigate = useNavigate()
  const location = useLocation()
  const [email, setEmail] = useState('')
  const [otp, setOtp] = useState('')
  const [codeSent, setCodeSent] = useState(false)

  const send = useMutation({
    mutationFn: () => sendOtp(email.trim().toLowerCase()),
    onSuccess: () => setCodeSent(true),
  })

  const verify = useMutation({
    mutationFn: () => verifyOtp(email.trim().toLowerCase(), otp),
    onSuccess: ({ admin: signedIn, access_token, refresh_token }) => {
      signIn(signedIn, { access_token, refresh_token })
      const from = (location.state as { from?: string } | null)?.from
      navigate(from ?? '/admin/products', { replace: true })
    },
  })

  if (admin) return <Navigate to="/admin/products" replace />

  const error = (send.error ?? verify.error) as ApiError | null
  const errorMessage = error ? (error.status === 429 ? 'Too many attempts. Please wait a minute.' : error.message) : null

  const submit = (event: FormEvent) => {
    event.preventDefault()
    if (codeSent) verify.mutate()
    else send.mutate()
  }

  const changeEmail = () => {
    setCodeSent(false)
    setOtp('')
    send.reset()
    verify.reset()
  }

  return (
    <div className="flex min-h-screen items-center justify-center p-4">
      <form onSubmit={submit} className="w-full max-w-sm space-y-4 rounded-lg bg-white p-6 shadow">
        <div>
          <h1 className="text-xl font-semibold">Market Admin</h1>
          <p className="text-sm text-slate-600">Sign in with a one-time code sent to your email.</p>
        </div>

        <Field label="Email" htmlFor="email">
          <Input
            id="email"
            type="email"
            autoComplete="email"
            required
            disabled={codeSent}
            value={email}
            onChange={(event) => setEmail(event.target.value)}
          />
        </Field>

        {codeSent && (
          <>
            <p className="text-sm text-slate-600">
              If this email belongs to an active store admin, a 6-digit code has been sent. It is valid for 5 minutes.
            </p>
            <Field label="Code" htmlFor="otp">
              <Input
                id="otp"
                inputMode="numeric"
                autoComplete="one-time-code"
                maxLength={6}
                pattern="\d{6}"
                required
                autoFocus
                value={otp}
                onChange={(event) => setOtp(event.target.value.replace(/\D/g, ''))}
              />
            </Field>
          </>
        )}

        <FormError message={errorMessage} />

        <Button type="submit" className="w-full" disabled={send.isPending || verify.isPending}>
          {codeSent ? 'Sign in' : 'Send code'}
        </Button>

        {codeSent && (
          <button type="button" onClick={changeEmail} className="w-full text-center text-sm text-slate-600 underline">
            Use a different email or request a new code
          </button>
        )}
      </form>
    </div>
  )
}
