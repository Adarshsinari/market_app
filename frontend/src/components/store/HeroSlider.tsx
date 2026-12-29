import { ChevronLeft, ChevronRight } from 'lucide-react'
import { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'

import { useStoreInfo } from '@/api/store'
import { useStoreBanners, type StoreBanner } from '@/api/banners'
import { Container } from '@/components/store/Container'
import { LoadingRegion, Skeleton } from '@/components/ui/skeleton'
import { cn } from '@/lib/utils'

const INTERVAL_MS = 5000

const buttonClass =
  'mt-3 inline-flex h-9 items-center rounded-md bg-white px-4 text-sm font-medium text-slate-900 hover:bg-slate-200'

function SlideButton({ banner }: { banner: StoreBanner }) {
  if (!banner.link || !banner.button_label) return null

  // A path stays inside the app; anything else is a full address.
  return banner.link.startsWith('/') ? (
    <Link to={banner.link} className={buttonClass} tabIndex={-1}>
      {banner.button_label}
    </Link>
  ) : (
    <a href={banner.link} className={buttonClass} tabIndex={-1} rel="noreferrer">
      {banner.button_label}
    </a>
  )
}

function PictureLink({ banner }: { banner: StoreBanner }) {
  const props = { className: 'absolute inset-0', 'aria-label': banner.title || 'See this offer' }

  return banner.link.startsWith('/') ? <Link to={banner.link} {...props} /> : <a href={banner.link} rel="noreferrer" {...props} />
}

/** The home page slides set by the store's admin. Shows nothing when there are none. */
export function HeroSlider() {
  const query = useStoreBanners()
  const width = useStoreInfo().data?.theme.banner_width ?? 'WIDE'
  const full = width === 'FULL'  // edge to edge: no side space and no rounded corners
  const banners = query.data ?? []
  const [index, setIndex] = useState(0)
  const [paused, setPaused] = useState(false)

  const count = banners.length
  const current = Math.min(index, Math.max(count - 1, 0))
  const reduceMotion =
    typeof window !== 'undefined' && window.matchMedia('(prefers-reduced-motion: reduce)').matches

  useEffect(() => {
    if (count < 2 || paused || reduceMotion) return

    const timer = setInterval(() => setIndex((value) => (value + 1) % count), INTERVAL_MS)
    return () => clearInterval(timer)
  }, [count, paused, reduceMotion])

  if (query.isPending) {
    return (
      <Container width={width} flush={full}>
        <LoadingRegion>
          <Skeleton className={`h-48 w-full sm:h-72 ${full ? 'rounded-none' : 'rounded-lg'}`} />
        </LoadingRegion>
      </Container>
    )
  }

  if (count === 0) return null

  const go = (to: number) => setIndex((to + count) % count)

  return (
    <Container width={width} flush={full}>
    <section
      aria-roledescription="carousel"
      aria-label="Offers"
      className={`relative overflow-hidden bg-slate-900 ${full ? '' : 'rounded-lg'}`}
      onMouseEnter={() => setPaused(true)}
      onMouseLeave={() => setPaused(false)}
      onFocus={() => setPaused(true)}
      onBlur={() => setPaused(false)}
    >
      <div className="flex transition-transform duration-500" style={{ transform: `translateX(-${current * 100}%)` }}>
        {banners.map((banner, position) => (
          <div
            key={banner.id}
            role="group"
            aria-roledescription="slide"
            aria-label={`${position + 1} of ${count}`}
            aria-hidden={position !== current}
            className="relative aspect-[16/6] min-w-full"
          >
            <img src={banner.image} alt={banner.title} className="size-full object-cover" />
            {/* Text, the dark fade behind it and the button only appear when the admin filled them in. */}
            {(banner.title || banner.subtitle || (banner.link && banner.button_label)) && (
              <div className="absolute inset-0 flex flex-col justify-center bg-gradient-to-r from-black/60 to-transparent p-6 text-white sm:p-10">
                {banner.title && <h2 className="max-w-md text-2xl font-semibold sm:text-4xl">{banner.title}</h2>}
                {banner.subtitle && <p className="mt-2 max-w-md text-sm sm:text-base">{banner.subtitle}</p>}
                <div>{position === current && <SlideButton banner={banner} />}</div>
              </div>
            )}
            {/* A link with no button text makes the whole picture the link. */}
            {banner.link && !banner.button_label && position === current && <PictureLink banner={banner} />}
          </div>
        ))}
      </div>

      {count > 1 && (
        <>
          <button
            type="button"
            aria-label="Previous slide"
            onClick={() => go(current - 1)}
            className="absolute top-1/2 left-2 -translate-y-1/2 rounded-full bg-white/80 p-1.5 hover:bg-white"
          >
            <ChevronLeft size={18} />
          </button>
          <button
            type="button"
            aria-label="Next slide"
            onClick={() => go(current + 1)}
            className="absolute top-1/2 right-2 -translate-y-1/2 rounded-full bg-white/80 p-1.5 hover:bg-white"
          >
            <ChevronRight size={18} />
          </button>
          <div className="absolute inset-x-0 bottom-2 flex justify-center gap-2">
            {banners.map((banner, position) => (
              <button
                key={banner.id}
                type="button"
                aria-label={`Go to slide ${position + 1}`}
                aria-current={position === current}
                onClick={() => go(position)}
                className={cn('size-2.5 rounded-full', position === current ? 'bg-white' : 'bg-white/50')}
              />
            ))}
          </div>
        </>
      )}
    </section>
    </Container>
  )
}
