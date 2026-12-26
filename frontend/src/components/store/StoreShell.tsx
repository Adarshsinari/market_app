import { Search } from 'lucide-react'
import { useState, type FormEvent } from 'react'
import { Link, Outlet, useNavigate, useSearchParams } from 'react-router-dom'

import { useStoreInfo } from '@/api/store'
import { Input } from '@/components/ui/input'

export function StoreShell() {
  const info = useStoreInfo()
  const navigate = useNavigate()
  const [params] = useSearchParams()
  // Typing is local; the URL changes when the search is submitted.
  const [search, setSearch] = useState(params.get('q') ?? '')

  const submit = (event: FormEvent) => {
    event.preventDefault()
    const query = search.trim()
    navigate(query ? `/?q=${encodeURIComponent(query)}` : '/')
  }

  return (
    <div className="flex min-h-screen flex-col">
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
        </div>
      </header>

      <main className="mx-auto w-full max-w-6xl flex-1 px-4 py-6">
        <Outlet />
      </main>

      <footer className="border-t border-slate-200 bg-white py-4 text-center text-xs text-slate-500">
        {info.data?.name}
      </footer>
    </div>
  )
}
