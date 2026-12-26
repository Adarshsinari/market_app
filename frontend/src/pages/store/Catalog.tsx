import { useState } from 'react'
import { Link, useParams, useSearchParams } from 'react-router-dom'

import {
  useStoreCategories,
  useStoreProducts,
  type StoreCategory,
  type StoreOrdering,
} from '@/api/store'
import { Button } from '@/components/ui/button'
import { Input, Select } from '@/components/ui/input'
import { HeroSlider } from '@/components/store/HeroSlider'
import { LatestProducts } from '@/components/store/LatestProducts'
import { ProductCard } from '@/components/store/ProductCard'
import { ApiError } from '@/lib/api'
import { cn } from '@/lib/utils'

const PAGE_SIZE = 12

const ORDERINGS: { value: StoreOrdering; label: string }[] = [
  { value: 'newest', label: 'Newest' },
  { value: 'price_asc', label: 'Price: low to high' },
  { value: 'price_desc', label: 'Price: high to low' },
  { value: 'name', label: 'Name' },
]

function findCategory(nodes: StoreCategory[], slug: string): StoreCategory | undefined {
  for (const node of nodes) {
    if (node.slug === slug) return node
    const found = findCategory(node.children, slug)
    if (found) return found
  }
}

function CategoryLinks({
  nodes,
  current,
  search,
  depth = 0,
}: {
  nodes: StoreCategory[]
  current?: string
  search: string
  depth?: number
}) {
  return (
    <ul className="space-y-1">
      {nodes.map((node) => (
        <li key={node.id}>
          <Link
            to={`/c/${node.slug}${search}`}
            style={{ paddingLeft: 8 + depth * 12 }}
            className={cn(
              'block rounded py-1 pr-2 text-sm hover:bg-slate-200',
              node.slug === current && 'bg-slate-200 font-medium',
            )}
          >
            {node.name}
          </Link>
          {node.children.length > 0 && <CategoryLinks nodes={node.children} current={current} search={search} depth={depth + 1} />}
        </li>
      ))}
    </ul>
  )
}

type FilterProps = {
  minPrice: string
  maxPrice: string
  inStock: boolean
  onChange: (changes: Record<string, string | null>) => void
}

/** Price range and stock filter. The range applies when the shopper presses Apply. */
function Filters({ minPrice, maxPrice, inStock, onChange }: FilterProps) {
  const [min, setMin] = useState(minPrice)
  const [max, setMax] = useState(maxPrice)
  const active = Boolean(minPrice || maxPrice || inStock)

  return (
    <form
      aria-label="Filters"
      className="mt-6 space-y-3 border-t border-slate-200 pt-4"
      onSubmit={(event) => {
        event.preventDefault()
        onChange({ min_price: min.trim() || null, max_price: max.trim() || null })
      }}
    >
      <p className="text-sm font-medium">Price (₹)</p>
      <div className="flex items-center gap-2">
        <Input type="number" min={0} inputMode="decimal" placeholder="Min" aria-label="Minimum price" value={min} onChange={(event) => setMin(event.target.value)} />
        <span className="text-slate-400">–</span>
        <Input type="number" min={0} inputMode="decimal" placeholder="Max" aria-label="Maximum price" value={max} onChange={(event) => setMax(event.target.value)} />
      </div>
      <Button type="submit" variant="outline" size="sm" className="w-full">
        Apply
      </Button>
      <label className="flex items-center gap-2 text-sm">
        <input type="checkbox" checked={inStock} onChange={(event) => onChange({ in_stock: event.target.checked ? 'true' : null })} />
        In stock only
      </label>
      {active && (
        <button
          type="button"
          className="text-sm underline"
          onClick={() => onChange({ min_price: null, max_price: null, in_stock: null })}
        >
          Clear filters
        </button>
      )}
    </form>
  )
}

export function CatalogPage() {
  const { slug } = useParams()
  const [params, setParams] = useSearchParams()

  const q = params.get('q') ?? ''
  const ordering = (params.get('ordering') ?? 'newest') as StoreOrdering
  const offset = Math.max(0, Number(params.get('offset')) || 0)
  const minPrice = params.get('min_price') ?? ''
  const maxPrice = params.get('max_price') ?? ''
  const inStock = params.get('in_stock') === 'true'
  // Moving to another category keeps what is being searched for.
  const search = q ? `?q=${encodeURIComponent(q)}` : ''

  const categories = useStoreCategories()
  const products = useStoreProducts({
    category: slug,
    q,
    ordering,
    min_price: minPrice || undefined,
    max_price: maxPrice || undefined,
    in_stock: inStock ? 'true' : undefined,
    limit: PAGE_SIZE,
    offset,
  })

  const category = slug && categories.data ? findCategory(categories.data, slug) : undefined
  const count = products.data?.count ?? 0

  const update = (changes: Record<string, string | null>) => {
    const next = new URLSearchParams(params)
    for (const [key, value] of Object.entries(changes)) {
      if (value) next.set(key, value)
      else next.delete(key)
    }
    setParams(next)
  }

  const notFound = products.error instanceof ApiError && products.error.status === 404

  // The slider and the Latest row belong to the plain home page only.
  const isHome = !slug && !q && offset === 0 && !minPrice && !maxPrice && !inStock

  const title = q ? `Results for “${q}”` : (category?.name ?? 'All products')

  return (
    <div className="flex flex-col gap-6 md:flex-row">
      <nav aria-label="Categories" className="md:w-52 md:shrink-0">
        <Link
          to={`/${search}`}
          className={cn('mb-1 block rounded px-2 py-1 text-sm hover:bg-slate-200', !slug && 'bg-slate-200 font-medium')}
        >
          All products
        </Link>
        {categories.data && <CategoryLinks nodes={categories.data} current={slug} search={search} />}

        <Filters
          key={`${minPrice}-${maxPrice}`}
          minPrice={minPrice}
          maxPrice={maxPrice}
          inStock={inStock}
          onChange={(changes) => update({ ...changes, offset: null })}
        />
      </nav>

      <div className="min-w-0 flex-1 space-y-4">
        {isHome && (
          <div className="space-y-6 pb-2">
            <HeroSlider />
            <LatestProducts />
          </div>
        )}
        {notFound ? (
          <div className="rounded-lg bg-white p-8 text-center">
            <p className="font-medium">This category does not exist.</p>
            <Link to="/" className="text-sm underline">
              Back to all products
            </Link>
          </div>
        ) : (
          <>
            <div className="flex flex-wrap items-center justify-between gap-2">
              <div>
                <h1 id="all" className="text-2xl font-semibold">{title}</h1>
                {products.data && <p className="text-sm text-slate-500">{count} {count === 1 ? 'product' : 'products'}</p>}
              </div>
              <Select
                className="w-48"
                aria-label="Sort by"
                value={ordering}
                onChange={(event) => update({ ordering: event.target.value === 'newest' ? null : event.target.value, offset: null })}
              >
                {ORDERINGS.map(({ value, label }) => (
                  <option key={value} value={value}>
                    {label}
                  </option>
                ))}
              </Select>
            </div>

            {products.isError && <p className="text-sm text-red-600">Could not load products. Please try again.</p>}
            {products.isPending && <p className="text-sm text-slate-500">Loading…</p>}
            {products.data && products.data.data.length === 0 && (
              <p className="rounded-lg bg-white p-8 text-center text-slate-600">No products found.</p>
            )}

            <div className="grid grid-cols-2 gap-4 lg:grid-cols-3">
              {products.data?.data.map((product) => (
                <ProductCard key={product.id} product={product} />
              ))}
            </div>

            {count > PAGE_SIZE && (
              <div className="flex items-center justify-center gap-3 text-sm">
                <Button
                  variant="outline"
                  size="sm"
                  disabled={offset === 0}
                  onClick={() => update({ offset: offset - PAGE_SIZE > 0 ? String(offset - PAGE_SIZE) : null })}
                >
                  Previous
                </Button>
                <span className="text-slate-600">
                  {offset + 1}–{Math.min(offset + PAGE_SIZE, count)} of {count}
                </span>
                <Button
                  variant="outline"
                  size="sm"
                  disabled={offset + PAGE_SIZE >= count}
                  onClick={() => update({ offset: String(offset + PAGE_SIZE) })}
                >
                  Next
                </Button>
              </div>
            )}
          </>
        )}
      </div>
    </div>
  )
}
