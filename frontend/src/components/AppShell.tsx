import { Building2, FileText, Flame, GalleryHorizontal, Star, LayoutDashboard, LogOut, Package, Palette, ReceiptText, Tags, Users } from 'lucide-react'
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
  { to: '/admin/theme', label: 'Store colours', icon: Palette },
  { to: '/admin/reviews', label: 'Reviews', icon: Star },
  { to: '/admin/policies', label: 'Policies', icon: FileText },
  { to: '/admin/customers', label: 'Customers', icon: Users },
]

const superLinks = [dashboard, { to: '/admin/clients', label: 'Clients', icon: Building2 }]

export function AppShell() {
  const { admin, signOut } = useAuth()
  const links = admin?.role === 'SUPER_USER' ? superLinks : storeLinks

  return (
    <div className="flex min-h-screen">
      <aside className="w-56 shrink-0 border-r border-slate-200 bg-white p-4">
        <p className="mb-6 text-lg font-semibold">Market Admin</p>
        <nav className="flex flex-col gap-1">
          {links.map(({ to, label, icon: Icon }) => (
            <NavLink
              key={to}
              to={to}
              className={({ isActive }) =>
                cn(
                  'flex items-center gap-2 rounded-md px-3 py-2 text-sm',
                  isActive ? 'bg-slate-900 text-white' : 'hover:bg-slate-100',
                )
              }
            >
              <Icon size={16} />
              {label}
            </NavLink>
          ))}
        </nav>
      </aside>

      <div className="flex min-w-0 flex-1 flex-col">
        <header className="flex items-center justify-end gap-4 border-b border-slate-200 bg-white px-6 py-3">
          <div className="text-right text-sm">
            <p className="font-medium">{admin?.name}</p>
            <p className="text-slate-500">{admin?.email}</p>
          </div>
          <Button variant="outline" size="sm" onClick={() => void signOut()}>
            <LogOut size={14} />
            Log out
          </Button>
        </header>

        <main className="flex-1 p-6">
          <Outlet />
        </main>
      </div>
    </div>
  )
}
