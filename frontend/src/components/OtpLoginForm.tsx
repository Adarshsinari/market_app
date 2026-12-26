import { useMutation } from '@tanstack/react-query'
import { useState, type FormEvent } from 'react'

import { ApiError } from '@/lib/api'

import { Field, FormError } from './Field'
import { Button } from './ui/button'
import { Input } from './ui/input'

type OtpLoginFormProps = {
  title: string
  send: (email: string) => Promise<unknown>
  // Signs in on success. A rejection is shown as the error.
  verify: (email: string, otp: string) => Promise<unknown>
}

/** Email, then the 6-digit code sent to it. Used by both the storefront and the admin portal. */
export function OtpLoginForm({ title, send, verify }: OtpLoginFormProps) {
  const [email, setEmail] = useState('')
  const [otp, setOtp] = useState('')
  const [codeSent, setCodeSent] = useState(false)

  const clean = () => email.trim().toLowerCase()

  const sendCode = useMutation({
    mutationFn: () => send(clean()),
    onSuccess: () => setCodeSent(true),
  })

  const verifyCode = useMutation({ mutationFn: () => verify(clean(), otp) })

  const error = (sendCode.error ?? verifyCode.error) as ApiError | null
  const errorMessage = error ? (error.status === 429 ? 'Too many attempts. Please wait a minute.' : error.message) : null

  const submit = (event: FormEvent) => {
    event.preventDefault()
    if (codeSent) verifyCode.mutate()
    else sendCode.mutate()
  }

  const changeEmail = () => {
    setCodeSent(false)
    setOtp('')
    sendCode.reset()
    verifyCode.reset()
  }

  return (
    <form onSubmit={submit} className="w-full max-w-sm space-y-4 rounded-lg bg-white p-6 shadow">
      <div>
        <h1 className="text-xl font-semibold">{title}</h1>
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
            If this email can sign in, a 6-digit code has been sent. It is valid for 5 minutes.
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

      <Button type="submit" className="w-full" disabled={sendCode.isPending || verifyCode.isPending}>
        {codeSent ? 'Sign in' : 'Send code'}
      </Button>

      {codeSent && (
        <button type="button" onClick={changeEmail} className="w-full text-center text-sm text-slate-600 underline">
          Use a different email or request a new code
        </button>
      )}
    </form>
  )
}
