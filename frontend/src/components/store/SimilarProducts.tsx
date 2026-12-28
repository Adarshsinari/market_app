import { useSimilarProducts } from '@/api/store'
import { ProductCard, ProductGridSkeleton } from '@/components/store/ProductCard'

/** Other products like the one on the page. Shows nothing when there are none. */
export function SimilarProducts({ slug }: { slug: string }) {
  const similar = useSimilarProducts(slug)
  const products = similar.data ?? []

  if (!similar.isPending && products.length === 0) return null

  return (
    <section aria-labelledby="similar-heading" className="space-y-3">
      <h2 id="similar-heading" className="text-xl font-semibold">
        Similar products
      </h2>
      {similar.isPending ? (
        <ProductGridSkeleton />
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
