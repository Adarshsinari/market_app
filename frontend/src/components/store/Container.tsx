import type { ReactNode } from 'react'

import { useStoreInfo } from '@/api/store'
import type { SectionColour, StoreWidth } from '@/api/theme'
import { cn } from '@/lib/utils'

/** The widest the content gets for each choice the admin can make. */
const MAX_WIDTH: Record<StoreWidth, string> = {
  NARROW: 'max-w-5xl',
  STANDARD: 'max-w-6xl',
  WIDE: 'max-w-[96rem]',
  FULL: 'max-w-none',
}

/** Centres content to a width, with side padding (none when `flush`, so a picture can touch the screen edges). */
export function Container({ width = 'WIDE', flush = false, className, children }: { width?: StoreWidth; flush?: boolean; className?: string; children: ReactNode }) {
  return <div className={cn('mx-auto w-full', MAX_WIDTH[width], !flush && 'px-4 sm:px-6 lg:px-8', className)}>{children}</div>
}

/**
 * A row of the home page. Its colour (when the admin set one) runs across the whole page, from the
 * top of the row to the bottom, and the content inside keeps the admin's chosen width. Rows touch
 * each other and carry their own vertical space, so a coloured band has no gap above or below it.
 */
export function HomeSection({ colour, labelledBy, children }: { colour?: SectionColour; labelledBy: string; children: ReactNode }) {
  const theme = useStoreInfo().data?.theme
  const background = colour ? theme?.[colour] : undefined

  return (
    <section aria-labelledby={labelledBy} className={background ? 'py-6' : 'py-4'} style={background ? { backgroundColor: background } : undefined}>
      <Container width={theme?.sections_width} className="space-y-3">
        {children}
      </Container>
    </section>
  )
}
