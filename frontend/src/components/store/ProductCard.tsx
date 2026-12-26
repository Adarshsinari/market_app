import { Link } from 'react-router-dom'

import type { StoreProductCard } from '@/api/store'
import { formatPrice } from '@/lib/money'

export function ProductCard({ product }: { product: StoreProductCard }) {
  return (
    <Link
      to={`/p/${product.slug}`}
      className="group block overflow-hidden rounded-lg bg-white shadow-sm transition-shadow hover:shadow-md"
    >
      <div className="aspect-square bg-slate-100">
        {product.image && (
          <img src={product.image} alt={product.name} loading="lazy" className="size-full object-cover" />
        )}
      </div>
      <div className="space-y-1 p-3">
        <p className="truncate font-medium group-hover:underline">{product.name}</p>
        <p className="text-sm">
          {formatPrice(product.price_from)}
          {!product.in_stock && <span className="ml-2 text-xs text-slate-500">Out of stock</span>}
        </p>
      </div>
    </Link>
  )
}
