import { Info } from 'lucide-react'
import { useId } from 'react'

/** A small "i" next to a label. The message shows on hover, keyboard focus or tap. */
export function InfoTip({ label, children }: { label: string; children: string }) {
  const id = useId()

  return (
    <span className="group relative inline-flex align-middle">
      <button
        type="button"
        aria-label={`About ${label}`}
        aria-describedby={id}
        className="rounded-full p-0.5 text-slate-400 hover:text-slate-700 focus-visible:text-slate-700 focus-visible:outline-2 focus-visible:outline-slate-900"
      >
        <Info size={14} />
      </button>
      <span
        id={id}
        role="tooltip"
        className="pointer-events-none invisible absolute top-full left-1/2 z-20 mt-1 w-56 -translate-x-1/2 rounded-md bg-slate-900 p-2 text-xs font-normal text-white shadow-lg group-focus-within:visible group-hover:visible"
      >
        {children}
      </span>
    </span>
  )
}
