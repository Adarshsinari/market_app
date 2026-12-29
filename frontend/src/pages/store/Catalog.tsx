import { ChevronDown, SlidersHorizontal } from 'lucide-react'
import { useState } from 'react'
import { Link, useLocation, useParams, useSearchParams } from 'react-router-dom'

import {
  useStoreCategories,
  useStoreProducts,
  type StoreCategory,
  type StoreOrdering,
} from '@/api/store'
import { Button } from '@/components/ui/button'
import { Input, Select } from '@/components/ui/input'
import type { Placement } from '@/api/bestsellers'
import { useStoreHome, type CategoryTile } from '@/api/homeSections'
import { Bestsellers } from '@/components/store/Bestsellers'
import { HeroSlider } from '@/components/store/HeroSlider'
import { CustomSection } from '@/components/store/CustomSection'
import { LatestProducts } from '@/components/store/LatestProducts'
import { Container, HomeSection } from '@/components/store/Container'
import { ProductCard, ProductGridSkeleton } from '@/components/store/ProductCard'
import { LoadingRegion, Skeleton } from '@/components/ui/skeleton'
import { ApiError } from '@/lib/api'
import { cn } from '@/lib/utils'

const PAGE_SIZE = 12

const ORDERINGS: { value: StoreOrdering; label: string }[] = [
  { value: 'newest', label: 'Newest' },
  { value: 'price_asc', label: 'Price: low to high' },
  { value: 'price_desc', label: 'Price: high to low' },
  { value: 'rating', label: 'Top rated' },
]

/** The categories from the top level down to this slug, or [] when it is not found. */
function pathTo(nodes: StoreCategory[], slug: string): StoreCategory[] {
  for (const node of nodes) {
    if (node.slug === slug) return [node]

    const below = pathTo(node.children, slug)
    if (below.length > 0) return [node, ...below]
  }

  return []
}

/** A soft abstract background for a tile without a picture. The colours come from the name, so each tile differs. */
function abstractBackground(name: string) {
  let hash = 0
  for (const char of name) hash = (hash * 31 + char.charCodeAt(0)) % 360

  const hue = (offset: number) => (hash + offset) % 360

  return {
    backgroundColor: `hsl(${hue(0)} 45% 32%)`,
    backgroundImage: [
      `radial-gradient(circle at 15% 20%, hsl(${hue(40)} 70% 60% / 0.65) 0, transparent 45%)`,
      `radial-gradient(circle at 85% 30%, hsl(${hue(150)} 65% 55% / 0.55) 0, transparent 40%)`,
      `radial-gradient(circle at 60% 95%, hsl(${hue(260)} 70% 65% / 0.6) 0, transparent 50%)`,
      `linear-gradient(135deg, hsl(${hue(0)} 50% 38%), hsl(${hue(320)} 55% 24%))`,
    ].join(', '),
  }
}

/** The top level categories as picture tiles, for the home page. The tiles stretch to fill the row. */
function CategoryTiles({ nodes, title }: { nodes: CategoryTile[]; title: string }) {
  if (nodes.length === 0) return null

  return (
    <HomeSection colour="categories_color" labelledBy="categories-heading">
      <h2 id="categories-heading" className="text-xl font-semibold">
        {title}
      </h2>
      <ul className="grid grid-cols-[repeat(auto-fit,minmax(10rem,1fr))] gap-3">
        {nodes.map((node) => (
          <li key={node.id}>
            <Link
              to={`/c/${node.slug}`}
              style={node.image ? undefined : abstractBackground(node.name)}
              className="group relative block aspect-[4/3] overflow-hidden rounded-lg bg-slate-800 shadow-sm"
            >
              {node.image && (
                <img
                  src={node.image}
                  alt=""
                  loading="lazy"
                  className="size-full object-cover transition-transform duration-300 group-hover:scale-105"
                />
              )}
              <span className="absolute inset-0 flex items-end bg-gradient-to-t from-black/60 via-black/5 to-transparent p-3 font-medium text-white">
                {node.name}
              </span>
            </Link>
          </li>
        ))}
      </ul>
    </HomeSection>
  )
}

/**
 * Where the shopper is and where they can go next: the path from All products,
 * then the subcategories (or, on a last-level category, its siblings).
 */
function CategoryTrail({ tree, trail, search }: { tree: StoreCategory[]; trail: StoreCategory[]; search: string }) {
  const current = trail.at(-1)
  const parent = trail.length > 1 ? trail[trail.length - 2] : undefined
  const choices = !current ? tree : current.children.length > 0 ? current.children : (parent?.children ?? tree)

  return (
    <div className="space-y-2">
      <nav aria-label="Breadcrumb" className="flex flex-wrap items-center gap-1 text-sm text-slate-500">
        <Link to={`/products${search}`} className="hover:underline">
          All products
        </Link>
        {trail.map((node, position) => (
          <span key={node.id} className="flex items-center gap-1">
            <span aria-hidden>/</span>
            {position === trail.length - 1 ? (
              <span aria-current="page" className="font-medium text-slate-900">
                {node.name}
              </span>
            ) : (
              <Link to={`/c/${node.slug}${search}`} className="hover:underline">
                {node.name}
              </Link>
            )}
          </span>
        ))}
      </nav>

      {choices.length > 0 && (
        <ul aria-label="Categories" className="flex flex-wrap gap-2">
          {choices.map((node) => (
            <li key={node.id}>
              <Link
                to={`/c/${node.slug}${search}`}
                aria-current={node.slug === current?.slug ? 'page' : undefined}
                className={cn(
                  'inline-block rounded-full border px-3 py-1 text-sm',
                  node.slug === current?.slug
                    ? 'border-slate-900 bg-slate-900 text-white'
                    : 'border-slate-300 bg-white hover:bg-slate-100',
                )}
              >
                {node.name}
              </Link>
            </li>
          ))}
        </ul>
      )}
    </div>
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
  // On a phone the bar stays folded away until asked for; from `sm` up it is always shown.
  const [open, setOpen] = useState(false)

  return (
    <>
    <button
      type="button"
      aria-expanded={open}
      aria-controls="store-filters"
      onClick={() => setOpen((value) => !value)}
      className="flex h-10 w-full items-center justify-between rounded-lg bg-white px-3 text-sm font-medium shadow-sm sm:hidden"
    >
      <span className="flex items-center gap-2">
        <SlidersHorizontal size={16} />
        Filters
        {active && <span className="size-2 rounded-full bg-slate-900" aria-label="Filters are on" />}
      </span>
      <ChevronDown size={16} className={open ? 'rotate-180' : ''} />
    </button>
    <form
      id="store-filters"
      aria-label="Filters"
      className={`${open ? 'flex' : 'hidden'} flex-wrap items-center gap-3 rounded-lg bg-white p-3 text-sm shadow-sm sm:flex`}
      onSubmit={(event) => {
        event.preventDefault()
        onChange({ min_price: min.trim() || null, max_price: max.trim() || null })
      }}
    >
      <span className="font-medium">Price (₹)</span>
      <div className="flex items-center gap-2">
        <Input className="w-24" type="number" min={0} inputMode="decimal" placeholder="Min" aria-label="Minimum price" value={min} onChange={(event) => setMin(event.target.value)} />
        <span className="text-slate-400">–</span>
        <Input className="w-24" type="number" min={0} inputMode="decimal" placeholder="Max" aria-label="Maximum price" value={max} onChange={(event) => setMax(event.target.value)} />
      </div>
      <Button type="submit" variant="outline" size="sm">
        Apply
      </Button>
      <label className="flex items-center gap-2">
        <input type="checkbox" checked={inStock} onChange={(event) => onChange({ in_stock: event.target.checked ? 'true' : null })} />
        In stock only
      </label>
      {active && (
        <button
          type="button"
          className="underline"
          onClick={() => onChange({ min_price: null, max_price: null, in_stock: null })}
        >
          Clear filters
        </button>
      )}
    </form>
    </>
  )
}

export function CatalogPage() {
  const { slug } = useParams()
  const { pathname } = useLocation()
  const [params, setParams] = useSearchParams()

  const q = params.get('q') ?? ''
  const ordering = (params.get('ordering') ?? 'newest') as StoreOrdering
  const offset = Math.max(0, Number(params.get('offset')) || 0)
  const minPrice = params.get('min_price') ?? ''
  const maxPrice = params.get('max_price') ?? ''
  const inStock = params.get('in_stock') === 'true'
  // Moving to another category keeps what is being searched for.
  const search = q ? `?q=${encodeURIComponent(q)}` : ''

  // The slider, categories and Latest row make up the plain home page; the product list is everywhere else.
  const isHome = pathname === '/' && !slug && !q && offset === 0 && !minPrice && !maxPrice && !inStock && !params.get('ordering')

  const categories = useStoreCategories()
  // The home page loads in one request; it fills the cache for the slider and rows, which then render.
  const home = useStoreHome(isHome)
  const bestsellers = home.data?.bestsellers
  const categoriesRow = home.data?.categories_section
  const products = useStoreProducts({
    category: slug,
    q,
    ordering,
    min_price: minPrice || undefined,
    max_price: maxPrice || undefined,
    in_stock: inStock ? 'true' : undefined,
    limit: PAGE_SIZE,
    offset,
  }, !isHome)

  const tree = categories.data ?? []
  const trail = slug ? pathTo(tree, slug) : []
  const category = trail.at(-1)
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

  const title = q ? `Results for “${q}”` : (category?.name ?? 'All products')

  // The rows that share a place show as Categories, Latest, Bestsellers, then Custom.
  const rows = (place: Placement) => (
    <>
      {categoriesRow?.enabled && categoriesRow.placement === place && <CategoryTiles nodes={categoriesRow.categories} title={categoriesRow.title} />}
      <LatestProducts slot={place} />
      {bestsellers?.placement === place && <Bestsellers products={bestsellers.products} title={bestsellers.title} />}
      <CustomSection slot={place} />
    </>
  )

  if (isHome && home.isPending) {
    return (
      <div className="px-4 pt-6">
        <LoadingRegion>
          <Skeleton className="h-56 w-full rounded-lg sm:h-72" />
        </LoadingRegion>
        <div className="pt-6">
          <ProductGridSkeleton count={4} />
        </div>
      </div>
    )
  }

  if (isHome) {
    return (
      <div className="flex flex-col pt-6">
        <div className="pb-2">
          <HeroSlider />
        </div>
        {rows('TOP')}
        {rows('BOTTOM')}
      </div>
    )
  }

  const content = (
    <div className="space-y-4">
      {/* On a category page: the path and the next categories. On a search: the top level, to narrow it down. */}
      {!isHome && !notFound && (slug ? trail.length > 0 : true) && (
        <CategoryTrail tree={tree} trail={trail} search={search} />
      )}

      {!isHome && (
      <div className="min-w-0 space-y-4">
        {notFound ? (
          <div className="rounded-lg bg-white p-8 text-center">
            <p className="font-medium">This category does not exist.</p>
            <Link to="/" className="text-sm underline">
              Back to all products
            </Link>
          </div>
        ) : (
          <>
            <Filters
              key={`${minPrice}-${maxPrice}`}
              minPrice={minPrice}
              maxPrice={maxPrice}
              inStock={inStock}
              onChange={(changes) => update({ ...changes, offset: null })}
            />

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
            {products.isPending && <ProductGridSkeleton count={8} />}
            {products.data && products.data.data.length === 0 && (
              <p className="rounded-lg bg-white p-8 text-center text-slate-600">No products found.</p>
            )}

            <div className="grid grid-cols-2 gap-4 lg:grid-cols-4">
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
      )}
    </div>
  )

  // At "/" (home with filters on) the shell leaves the width to the page; elsewhere it has already centred it.
  return pathname === '/' ? <Container className="py-6">{content}</Container> : content
}
