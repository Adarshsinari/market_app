
import type { Placement } from '@/api/bestsellers'
import { useStoreLatest } from '@/api/homeSections'
import { HomeSection } from '@/components/store/Container'
import { ProductCard, ProductGridSkeleton } from '@/components/store/ProductCard'

/** The newest products. Whether it shows, its title and how many are the admin's choice. */
export function LatestProducts({ slot }: { slot: Placement }) {
  const latest = useStoreLatest()
  const products = latest.data?.products ?? []

  // Until the row's place is known, only its usual place (the bottom) holds the placeholder.
  if (latest.isPending ? slot !== 'BOTTOM' : latest.data?.placement !== slot || !latest.data.enabled || products.length === 0) return null

  return (
    <HomeSection colour="latest_color" labelledBy="latest-heading">
      <h2 id="latest-heading" className="text-xl font-semibold">
        {latest.data?.title ?? 'New Arrivals'}
      </h2>
      {latest.isPending ? (
        <ProductGridSkeleton count={4} />
      ) : (
        <div className="grid grid-cols-2 gap-4 lg:grid-cols-4">
          {products.map((product) => (
            <ProductCard key={product.id} product={product} />
          ))}
        </div>
      )}
    </HomeSection>
  )
}
