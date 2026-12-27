import { Link } from 'react-router-dom'

import { useStoreProducts } from '@/api/store'
import { ProductCard } from '@/components/store/ProductCard'

const SHOWN = 4

/** The newest products, for the top of the home page. */
export function LatestProducts() {
  const latest = useStoreProducts({ ordering: 'newest', limit: SHOWN, offset: 0 })
  const products = latest.data?.data ?? []

  if (products.length === 0) return null

  return (
    <section aria-labelledby="latest-heading" className="space-y-3">
      <div className="flex items-end justify-between">
        <h2 id="latest-heading" className="text-xl font-semibold">
          Latest
        </h2>
        <Link to="/products" className="text-sm underline">
          Browse everything
        </Link>
      </div>
      <div className="grid grid-cols-2 gap-4 lg:grid-cols-4">
        {products.map((product) => (
          <ProductCard key={product.id} product={product} />
        ))}
      </div>
    </section>
  )
}
