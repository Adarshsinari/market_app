import type { ComponentProps } from 'react'

import { cn } from '@/lib/utils'

/** A grey placeholder block shown while content loads. Decorative, so hidden from screen readers. */
export function Skeleton({ className, ...props }: ComponentProps<'div'>) {
  return <div aria-hidden className={cn('animate-pulse rounded bg-slate-200/70 motion-reduce:animate-none', className)} {...props} />
}

/** Wraps skeletons so screen readers hear "Loading" once instead of nothing. */
export function LoadingRegion({ className, children, label = 'Loading…' }: { className?: string; children: React.ReactNode; label?: string }) {
  return (
    <div role="status" className={className}>
      <span className="sr-only">{label}</span>
      {children}
    </div>
  )
}
