import { LoadingRegion, Skeleton } from '@/components/ui/skeleton'

/** Placeholder rows for inside a table body while its rows load. */
export function TableSkeletonRows({ columns, rows = 6 }: { columns: number; rows?: number }) {
  return (
    <>
      {Array.from({ length: rows }, (_, row) => (
        <tr key={row} aria-hidden>
          {Array.from({ length: columns }, (_, column) => (
            <td key={column} className="px-4 py-3">
              <Skeleton className="h-4 w-full max-w-32" />
            </td>
          ))}
        </tr>
      ))}
      <tr>
        <td className="sr-only" role="status">
          Loading…
        </td>
      </tr>
    </>
  )
}

/** Placeholder for a form or detail screen while it loads. */
export function PageSkeleton() {
  return (
    <LoadingRegion className="space-y-3">
      <Skeleton className="h-24 w-full rounded-lg" />
      <Skeleton className="h-40 w-full rounded-lg" />
    </LoadingRegion>
  )
}
