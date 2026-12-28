
import { useStoreProducts } from '@/api/store'
import { useSectionBand } from '@/lib/theme'
import { ProductCard, ProductGridSkeleton } from '@/components/store/ProductCard'

const SHOWN = 4

/** The newest products, for the top of the home page. */
export function LatestProducts() {
  const band = useSectionBand('latest_color')
  const latest = useStoreProducts({ ordering: 'newest', limit: SHOWN, offset: 0 })
  const products = latest.data?.data ?? []

  if (!latest.isPending && products.length === 0) return null

  return (
    <section aria-labelledby="latest-heading" className={`space-y-3 ${band.className ?? ''}`} style={band.style}>
      <h2 id="latest-heading" className="text-xl font-semibold">
        Latest
      </h2>
      {latest.isPending ? (
        <ProductGridSkeleton count={SHOWN} />
      ) : (
        <div className="grid grid-cols-2 gap-4 lg:grid-cols-4">
          {products.map((product) => (
            <ProductCard key={product.id} product={product} />
          ))}
        </div>
      )}
    </section>
  )
}
