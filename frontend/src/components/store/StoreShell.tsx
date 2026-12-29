import { Search, ShoppingCart } from 'lucide-react'
import { useEffect, useState, type CSSProperties, type FormEvent } from 'react'
import { Link, Outlet, useLocation, useNavigate, useSearchParams } from 'react-router-dom'

import { useStoreInfo } from '@/api/store'
import { POLICIES } from '@/pages/store/Policy'
import { AccountMenu } from '@/components/store/AccountMenu'
import { Container } from '@/components/store/Container'
import { Input } from '@/components/ui/input'
import { useCart } from '@/lib/cart'
import { readableOn } from '@/lib/colour'
import { backgroundStyle } from '@/lib/theme'

const YEAR = new Date().getFullYear()

export function StoreShell() {
  const info = useStoreInfo()
  const cart = useCart()
  const navigate = useNavigate()
  const { pathname } = useLocation()
  const [params] = useSearchParams()
  // Typing is local; the URL changes when the search is submitted.
  const [search, setSearch] = useState(params.get('q') ?? '')

  // The tab's icon and title come from the store; put the built-in ones back when leaving.
  const favicon = info.data?.theme.favicon
  const storeName = info.data?.name

  useEffect(() => {
    if (storeName) document.title = storeName
  }, [storeName])

  useEffect(() => {
    if (!favicon) return

    const link = document.createElement('link')
    link.rel = 'icon'
    link.href = favicon
    document.head.appendChild(link)

    return () => link.remove()
  }, [favicon])

  const submit = (event: FormEvent) => {
    event.preventDefault()
    const query = search.trim()
    navigate(query ? `/products?q=${encodeURIComponent(query)}` : '/products')
  }

  // The admin's colours. Anything left blank keeps the built-in look.
  const theme = info.data?.theme
  const style = {
    '--store-bg': theme?.background_color,
    '--store-surface': theme?.surface_color,
    '--store-text': theme?.text_color,
    '--store-accent': theme?.button_color,
    ...backgroundStyle(theme),
    '--store-accent-text': theme?.button_color ? readableOn(theme.button_color) : undefined,
  } as CSSProperties

  return (
    <div
      className={`store-root flex min-h-screen flex-col ${theme?.background_color ? '' : 'store-backdrop'}`}
      style={style}
      data-bg={theme?.background_color ? '' : undefined}
      data-surface={theme?.surface_color ? '' : undefined}
      data-text={theme?.text_color ? '' : undefined}
      data-accent={theme?.button_color ? '' : undefined}
    >
      <header className="border-b border-slate-200 bg-white">
        <div className="mx-auto flex max-w-[96rem] flex-wrap items-center gap-x-4 gap-y-2 px-4 py-3 sm:px-6 lg:px-8">
          <Link to="/" className="text-xl font-semibold">
            {info.data?.theme.logo ? (
              <img src={info.data.theme.logo} alt={info.data.name} className="h-9 max-w-32 object-contain sm:max-w-48" />
            ) : (
              (info.data?.name ?? 'Store')
            )}
          </Link>
          <form onSubmit={submit} role="search" className="relative order-last w-full sm:order-none sm:ml-auto sm:max-w-xs">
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

          <nav aria-label="Account" className="ml-auto flex items-center gap-1 text-sm sm:ml-0 sm:gap-3">
            <Link to="/cart" aria-label={`Cart, ${cart.count} items`} className="relative flex size-10 items-center justify-center sm:size-auto sm:p-1">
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

      {/* The home page lays out its own rows, each with the width the admin chose. */}
      <main className="flex-1">
        {pathname === '/' ? (
          <Outlet />
        ) : (
          <Container className="py-6">
            <Outlet />
          </Container>
        )}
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
