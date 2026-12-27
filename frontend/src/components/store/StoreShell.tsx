import { Search, ShoppingCart } from 'lucide-react'
import { useState, type FormEvent } from 'react'
import { Link, Outlet, useNavigate, useSearchParams } from 'react-router-dom'

import { useStoreInfo } from '@/api/store'
import { POLICIES } from '@/pages/store/Policy'
import { AccountMenu } from '@/components/store/AccountMenu'
import { Input } from '@/components/ui/input'
import { useCart } from '@/lib/cart'

const YEAR = new Date().getFullYear()

export function StoreShell() {
  const info = useStoreInfo()
  const cart = useCart()
  const navigate = useNavigate()
  const [params] = useSearchParams()
  // Typing is local; the URL changes when the search is submitted.
  const [search, setSearch] = useState(params.get('q') ?? '')

  const submit = (event: FormEvent) => {
    event.preventDefault()
    const query = search.trim()
    navigate(query ? `/products?q=${encodeURIComponent(query)}` : '/products')
  }

  return (
    <div className="store-backdrop flex min-h-screen flex-col">
      <header className="border-b border-slate-200 bg-white">
        <div className="mx-auto flex max-w-6xl items-center gap-4 px-4 py-3">
          <Link to="/" className="text-xl font-semibold">
            {info.data?.name ?? 'Store'}
          </Link>
          <form onSubmit={submit} role="search" className="relative ml-auto w-full max-w-xs">
            <Search size={14} className="absolute top-1/2 left-3 -translate-y-1/2 text-slate-400" />
            <Input
              className="pl-8"
              type="search"
              placeholder="Search products"
              aria-label="Search products"
              value={search}
              onChange={(event) => setSearch(event.target.value)}
            />
          </form>

          <nav aria-label="Account" className="flex items-center gap-3 text-sm">
            <Link to="/cart" aria-label={`Cart, ${cart.count} items`} className="relative p-1">
              <ShoppingCart size={20} />
              {cart.count > 0 && (
                <span className="absolute -top-1 -right-2 rounded-full bg-slate-900 px-1.5 text-xs text-white">
                  {cart.count}
                </span>
              )}
            </Link>
            <AccountMenu />
          </nav>
        </div>
      </header>

      <main className="mx-auto w-full max-w-6xl flex-1 px-4 py-6">
        <Outlet />
      </main>

      <footer className="border-t border-slate-200 bg-white py-5 text-center text-xs text-slate-500">
        <nav aria-label="Store policies" className="mb-2 flex flex-wrap justify-center gap-x-5 gap-y-1">
          {POLICIES.map((policy) => (
            <Link key={policy.slug} to={`/policies/${policy.slug}`} className="hover:text-slate-900 hover:underline">
              {policy.title}
            </Link>
          ))}
        </nav>
        <p>
          © {YEAR} {info.data?.name}
        </p>
      </footer>
    </div>
  )
}
