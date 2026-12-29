import type { ReactNode } from 'react'

import { InfoTip } from '@/components/InfoTip'

type FieldProps = {
  label: string
  error?: string
  hint?: string
  /** Help text shown from a small info icon next to the label, instead of a line under the field. */
  info?: string
  htmlFor?: string
  children: ReactNode
}

export function Field({ label, error, hint, info, htmlFor, children }: FieldProps) {
  return (
    <div className="space-y-1">
      <div className="flex items-center gap-1">
        <label htmlFor={htmlFor} className="text-sm font-medium">
          {label}
        </label>
        {info && <InfoTip label={label}>{info}</InfoTip>}
      </div>
      {children}
      {hint && !error && <p className="text-xs text-slate-500">{hint}</p>}
      {error && (
        <p role="alert" className="text-xs text-red-600">
          {error}
        </p>
      )}
    </div>
  )
}

export function FormError({ message }: { message: string | null }) {
  if (!message) return null

  return (
    <p role="alert" className="rounded-md bg-red-50 px-3 py-2 text-sm text-red-700">
      {message}
    </p>
  )
}
