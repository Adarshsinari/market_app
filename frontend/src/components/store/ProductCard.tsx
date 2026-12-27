import { Link } from 'react-router-dom'

import type { StoreProductCard } from '@/api/store'
import { Stars } from '@/components/Stars'
import { formatPrice } from '@/lib/money'

export function ProductCard({ product }: { product: StoreProductCard }) {
  return (
    <Link
      to={`/p/${product.slug}`}
      className="group block overflow-hidden rounded-lg bg-white shadow-sm transition-shadow hover:shadow-md"
    >
      <div className="relative aspect-square bg-slate-100">
        {product.image && (
          <img
            src={product.image}
            alt={product.name}
            loading="lazy"
            className={`size-full object-cover ${product.in_stock ? '' : 'opacity-60'}`}
          />
        )}
        {!product.in_stock && (
          <span className="absolute top-2 left-2 rounded bg-slate-900 px-2 py-0.5 text-xs font-medium text-white">
            Out of stock
          </span>
        )}
      </div>
      <div className="space-y-1 p-3">
        <p className="truncate font-medium group-hover:underline">{product.name}</p>
        {product.rating_avg !== null && product.rating_count > 0 && (
          <p className="flex items-center gap-1 text-xs text-slate-500">
            <Stars value={product.rating_avg} size={12} />
            <span>({product.rating_count})</span>
          </p>
        )}
        <p className="text-sm">
          {formatPrice(product.price_from)}
        </p>
      </div>
    </Link>
  )
}
