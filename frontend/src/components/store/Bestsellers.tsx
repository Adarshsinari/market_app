import type { StoreProductCard } from '@/api/store'
import { useSectionBand } from '@/lib/theme'
import { ProductCard } from '@/components/store/ProductCard'

/** The Bestsellers row for the home page. Shows nothing when there is nothing to show. */
export function Bestsellers({ products }: { products: StoreProductCard[] }) {
  const band = useSectionBand('bestsellers_color')

  if (products.length === 0) return null

  return (
    <section aria-labelledby="bestsellers-heading" className={`space-y-3 ${band.className ?? ''}`} style={band.style}>
      <h2 id="bestsellers-heading" className="text-xl font-semibold">
        Bestsellers
      </h2>
      <div className="grid grid-cols-2 gap-4 lg:grid-cols-4">
        {products.map((product) => (
          <ProductCard key={product.id} product={product} />
        ))}
      </div>
    </section>
  )
}
