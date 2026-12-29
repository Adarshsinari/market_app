import type { ComponentProps, ReactNode } from 'react'

import { Button } from '@/components/ui/button'
import { cn } from '@/lib/utils'

type DangerIconButtonProps = Omit<ComponentProps<typeof Button>, 'variant' | 'size' | 'children' | 'title'> & {
  /** The icon, for example `<Trash2 size={14} />`. */
  icon: ReactNode
  /** Said by screen readers and shown in a floating tag on hover and keyboard focus. */
  label: string
  /** Where the tag floats. Use `left` inside tables that scroll, where a tag above the first row would be cut off. */
  side?: 'top' | 'left'
}

const SIDES = {
  top: 'bottom-full left-1/2 mb-1.5 -translate-x-1/2',
  left: 'right-full top-1/2 mr-1.5 -translate-y-1/2',
}

/** An icon-only, soft red button for removing or switching something off, with a floating label. */
export function DangerIconButton({ icon, label, side = 'top', className, ...props }: DangerIconButtonProps) {
  return (
    <Button
      variant="outline"
      size="sm"
      aria-label={label}
      className={cn(
        'group relative border-red-200 bg-red-50 px-2.5 text-red-700 hover:border-red-300 hover:bg-red-100 focus-visible:outline-red-600',
        className,
      )}
      {...props}
    >
      {icon}
      <span
        role="tooltip"
        className={cn(
          'pointer-events-none absolute z-10 whitespace-nowrap rounded bg-slate-900 px-2 py-1 text-xs font-medium text-white opacity-0 shadow transition-opacity group-hover:opacity-100 group-focus-visible:opacity-100',
          SIDES[side],
        )}
      >
        {label}
      </span>
    </Button>
  )
}
