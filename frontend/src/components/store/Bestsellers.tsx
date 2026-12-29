import type { StoreProductCard } from '@/api/store'
import { HomeSection } from '@/components/store/Container'
import { ProductCard } from '@/components/store/ProductCard'

/** The Bestsellers row for the home page. Shows nothing when there is nothing to show. */
export function Bestsellers({ products, title }: { products: StoreProductCard[]; title: string }) {

  if (products.length === 0) return null

  return (
    <HomeSection colour="bestsellers_color" labelledBy="bestsellers-heading">
      <h2 id="bestsellers-heading" className="text-xl font-semibold">
        {title}
      </h2>
      <div className="grid grid-cols-2 gap-4 lg:grid-cols-4">
        {products.map((product) => (
          <ProductCard key={product.id} product={product} />
        ))}
      </div>
    </HomeSection>
  )
}
