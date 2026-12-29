import type { Placement } from '@/api/bestsellers'
import { useStoreCustom } from '@/api/homeSections'
import { HomeSection } from '@/components/store/Container'
import { ProductCard } from '@/components/store/ProductCard'

/** The admin's hand-picked row. Shows nothing until it is switched on and has a visible product. */
export function CustomSection({ slot }: { slot: Placement }) {
  const custom = useStoreCustom().data

  if (!custom || custom.placement !== slot || !custom.enabled || custom.products.length === 0) return null

  return (
    <HomeSection colour="custom_color" labelledBy="custom-heading">
      <h2 id="custom-heading" className="text-xl font-semibold">
        {custom.title}
      </h2>
      <div className="grid grid-cols-2 gap-4 lg:grid-cols-4">
        {custom.products.map((product) => (
          <ProductCard key={product.id} product={product} />
        ))}
      </div>
    </HomeSection>
  )
}
