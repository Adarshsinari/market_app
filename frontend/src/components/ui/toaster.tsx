import { CheckCircle2, X } from 'lucide-react'
import { useSyncExternalStore } from 'react'

import { dismissToast, getToasts, subscribeToasts } from '@/lib/toast'

/** The toast messages, bottom right. Mount it once per shell. */
export function Toaster() {
  const toasts = useSyncExternalStore(subscribeToasts, getToasts)

  return (
    <div aria-live="polite" className="pointer-events-none fixed right-4 bottom-4 z-50 flex w-[min(22rem,calc(100vw-2rem))] flex-col gap-2">
      {toasts.map((toast) => (
        <div
          key={toast.id}
          role="status"
          className="pointer-events-auto flex items-start gap-2 rounded-lg bg-slate-900 px-4 py-3 text-sm text-white shadow-lg"
        >
          <CheckCircle2 size={18} className="mt-0.5 shrink-0 text-green-400" />
          <span className="flex-1">{toast.text}</span>
          <button type="button" aria-label="Dismiss" className="shrink-0 text-slate-400 hover:text-white" onClick={() => dismissToast(toast.id)}>
            <X size={16} />
          </button>
        </div>
      ))}
    </div>
  )
}
