import { cn } from '@/lib/utils'

const colors: Record<string, string> = {
  ACTIVE: 'bg-green-100 text-green-800',
  DRAFT: 'bg-amber-100 text-amber-800',
  INACTIVE: 'bg-slate-200 text-slate-700',
  ARCHIVED: 'bg-slate-200 text-slate-700',
}

export function StatusBadge({ status }: { status: string }) {
  return (
    <span className={cn('rounded-full px-2 py-0.5 text-xs font-medium', colors[status] ?? colors.INACTIVE)}>
      {status.charAt(0) + status.slice(1).toLowerCase()}
    </span>
  )
}
