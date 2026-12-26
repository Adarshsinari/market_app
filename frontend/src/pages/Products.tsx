import { Plus } from 'lucide-react'
import { useState } from 'react'
import { Link } from 'react-router-dom'

import { flattenCategories, useCategories } from '@/api/categories'
import { useProducts, type Product } from '@/api/products'
import { FormError } from '@/components/Field'
import { Button } from '@/components/ui/button'
import { StatusBadge } from '@/components/ui/badge'
import { Input, Select } from '@/components/ui/input'
import { formatPrice } from '@/lib/money'

const PAGE_SIZE = 20

function priceRange(product: Product) {
  const prices = product.variants.filter((v) => v.status === 'ACTIVE').map((v) => Number(v.price))
  if (prices.length === 0) return '—'

  const low = formatPrice(Math.min(...prices))
  const high = formatPrice(Math.max(...prices))
  return low === high ? low : `${low} – ${high}`
}

export function ProductsPage() {
  const [q, setQ] = useState('')
  const [status, setStatus] = useState('')
  const [categoryId, setCategoryId] = useState('')
  const [offset, setOffset] = useState(0)

  const categories = useCategories()
  const products = useProducts({ q, status, category_id: categoryId, limit: PAGE_SIZE, offset })

  const flat = flattenCategories(categories.data ?? [])
  const names = new Map(flat.map(({ node }) => [node.id, node.name]))
  const count = products.data?.count ?? 0

  // Any filter change goes back to the first page.
  const filter = (set: (value: string) => void) => (value: string) => {
    set(value)
    setOffset(0)
  }

  return (
    <div className="mx-auto max-w-6xl space-y-4">
      <div className="flex items-center justify-between">
        <h1 className="text-2xl font-semibold">Products</h1>
        <Link
          to="/admin/products/new"
          className="inline-flex h-9 items-center gap-2 rounded-md bg-slate-900 px-4 text-sm font-medium text-white hover:bg-slate-700"
        >
          <Plus size={16} />
          New product
        </Link>
      </div>

      <div className="flex flex-wrap gap-2">
        <Input
          className="max-w-xs"
          placeholder="Search by name or slug"
          aria-label="Search products"
          value={q}
          onChange={(event) => filter(setQ)(event.target.value)}
        />
        <Select className="w-40" aria-label="Status" value={status} onChange={(event) => filter(setStatus)(event.target.value)}>
          <option value="">All statuses</option>
          <option value="DRAFT">Draft</option>
          <option value="ACTIVE">Active</option>
          <option value="ARCHIVED">Archived</option>
        </Select>
        <Select className="w-52" aria-label="Category" value={categoryId} onChange={(event) => filter(setCategoryId)(event.target.value)}>
          <option value="">All categories</option>
          {flat.map(({ node, depth }) => (
            <option key={node.id} value={node.id}>
              {'— '.repeat(depth - 1)}
              {node.name}
            </option>
          ))}
        </Select>
      </div>

      {products.isError && <FormError message="Could not load products." />}

      <div className="overflow-x-auto rounded-lg bg-white shadow-sm">
        <table className="w-full text-left text-sm">
          <thead className="border-b border-slate-200 text-slate-500">
            <tr>
              <th className="px-4 py-2 font-medium">Name</th>
              <th className="px-4 py-2 font-medium">Category</th>
              <th className="px-4 py-2 font-medium">Status</th>
              <th className="px-4 py-2 font-medium">Variants</th>
              <th className="px-4 py-2 font-medium">Price</th>
              <th className="px-4 py-2 font-medium">Stock</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-slate-100">
            {products.data?.data.map((product) => (
              <tr key={product.id} className="hover:bg-slate-50">
                <td className="px-4 py-2">
                  <div className="flex items-center gap-3">
                    {product.images[0] ? (
                      <img src={product.images[0].url} alt="" className="size-10 rounded object-cover" />
                    ) : (
                      <div className="size-10 rounded bg-slate-100" />
                    )}
                    <div>
                      <Link to={`/admin/products/${product.id}`} className="font-medium underline-offset-2 hover:underline">
                        {product.name}
                      </Link>
                      <p className="text-xs text-slate-400">{product.slug}</p>
                    </div>
                  </div>
                </td>
                <td className="px-4 py-2">{names.get(product.category_id) ?? '—'}</td>
                <td className="px-4 py-2">
                  <StatusBadge status={product.status} />
                </td>
                <td className="px-4 py-2">{product.variants.length}</td>
                <td className="px-4 py-2">{priceRange(product)}</td>
                <td className="px-4 py-2">
                  {product.variants.filter((v) => v.status === 'ACTIVE').reduce((sum, v) => sum + v.stock_quantity, 0)}
                </td>
              </tr>
            ))}
            {products.data && products.data.data.length === 0 && (
              <tr>
                <td colSpan={6} className="px-4 py-8 text-center text-slate-500">
                  No products found.
                </td>
              </tr>
            )}
            {products.isPending && (
              <tr>
                <td colSpan={6} className="px-4 py-8 text-center text-slate-500">
                  Loading…
                </td>
              </tr>
            )}
          </tbody>
        </table>
      </div>

      {count > PAGE_SIZE && (
        <div className="flex items-center justify-end gap-3 text-sm">
          <span className="text-slate-600">
            {offset + 1}–{Math.min(offset + PAGE_SIZE, count)} of {count}
          </span>
          <Button variant="outline" size="sm" disabled={offset === 0} onClick={() => setOffset(Math.max(0, offset - PAGE_SIZE))}>
            Previous
          </Button>
          <Button variant="outline" size="sm" disabled={offset + PAGE_SIZE >= count} onClick={() => setOffset(offset + PAGE_SIZE)}>
            Next
          </Button>
        </div>
      )}
    </div>
  )
}
