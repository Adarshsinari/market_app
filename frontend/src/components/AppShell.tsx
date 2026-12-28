import * as DialogPrimitive from '@radix-ui/react-dialog'
import { Building2, FileText, Flame, GalleryHorizontal, Star, LayoutDashboard, LogOut, Menu, Package, Palette, ReceiptText, Tags, Users, X } from 'lucide-react'
import { useState } from 'react'
import { NavLink, Outlet } from 'react-router-dom'

import { useAuth } from '@/lib/auth'
import { cn } from '@/lib/utils'

import { Button } from './ui/button'

const dashboard = { to: '/admin/dashboard', label: 'Dashboard', icon: LayoutDashboard }

const storeLinks = [
  dashboard,
  { to: '/admin/products', label: 'Products', icon: Package },
  { to: '/admin/categories', label: 'Categories', icon: Tags },
  { to: '/admin/orders', label: 'Orders', icon: ReceiptText },
  { to: '/admin/banners', label: 'Banners', icon: GalleryHorizontal },
  { to: '/admin/bestsellers', label: 'Bestsellers', icon: Flame },
  { to: '/admin/theme', label: 'Store look', icon: Palette },
  { to: '/admin/reviews', label: 'Reviews', icon: Star },
  { to: '/admin/policies', label: 'Policies', icon: FileText },
  { to: '/admin/customers', label: 'Customers', icon: Users },
]

const superLinks = [dashboard, { to: '/admin/clients', label: 'Clients', icon: Building2 }]

type NavLinkItem = (typeof storeLinks)[number]

function NavLinks({ links, onNavigate }: { links: NavLinkItem[]; onNavigate?: () => void }) {
  return (
    <nav aria-label="Admin" className="flex flex-col gap-1">
      {links.map(({ to, label, icon: Icon }) => (
        <NavLink
          key={to}
          to={to}
          onClick={onNavigate}
          className={({ isActive }) =>
            cn('flex items-center gap-2 rounded-md px-3 py-2 text-sm', isActive ? 'bg-slate-900 text-white' : 'hover:bg-slate-100')
          }
        >
          <Icon size={16} />
          {label}
        </NavLink>
      ))}
    </nav>
  )
}

export function AppShell() {
  const [menuOpen, setMenuOpen] = useState(false)
  const { admin, signOut } = useAuth()
  const links = admin?.role === 'SUPER_USER' ? superLinks : storeLinks

  return (
    <div className="flex min-h-screen">
      <aside className="hidden w-56 shrink-0 border-r border-slate-200 bg-white p-4 md:block">
        <p className="mb-6 text-lg font-semibold">Market Admin</p>
        <NavLinks links={links} />
      </aside>

      {/* On a phone the menu slides in from the left. */}
      <DialogPrimitive.Root open={menuOpen} onOpenChange={setMenuOpen}>
        <DialogPrimitive.Portal>
          <DialogPrimitive.Overlay className="fixed inset-0 z-40 bg-black/40 md:hidden" />
          <DialogPrimitive.Content className="fixed inset-y-0 left-0 z-50 w-64 overflow-y-auto bg-white p-4 shadow-xl md:hidden">
            <DialogPrimitive.Title className="mb-6 text-lg font-semibold">Market Admin</DialogPrimitive.Title>
            <DialogPrimitive.Description className="sr-only">Admin pages</DialogPrimitive.Description>
            <NavLinks links={links} onNavigate={() => setMenuOpen(false)} />
            <DialogPrimitive.Close aria-label="Close menu" className="absolute top-4 right-4 rounded p-1 hover:bg-slate-100">
              <X size={16} />
            </DialogPrimitive.Close>
          </DialogPrimitive.Content>
        </DialogPrimitive.Portal>
      </DialogPrimitive.Root>

      <div className="flex min-w-0 flex-1 flex-col">
        <header className="flex items-center gap-4 border-b border-slate-200 bg-white px-4 py-3 md:justify-end md:px-6">
          <Button variant="outline" size="sm" className="mr-auto md:hidden" aria-label="Open menu" onClick={() => setMenuOpen(true)}>
            <Menu size={16} />
          </Button>
          <div className="min-w-0 text-right text-sm">
            <p className="font-medium">{admin?.name}</p>
            <p className="hidden truncate text-slate-500 sm:block">{admin?.email}</p>
          </div>
          <Button variant="outline" size="sm" onClick={() => void signOut()}>
            <LogOut size={14} />
            Log out
          </Button>
        </header>

        <main className="flex-1 p-4 md:p-6">
          <Outlet />
        </main>
      </div>
    </div>
  )
}
