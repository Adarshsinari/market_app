import { cn } from '@/lib/utils'

/** A small square picture, or an empty box when there is none. */
export function Thumb({ src, className }: { src?: string | null; className?: string }) {
  return (
    <div className={cn('size-12 shrink-0 overflow-hidden rounded bg-slate-100', className)}>
      {src && <img src={src} alt="" loading="lazy" className="size-full object-cover" />}
    </div>
  )
}
