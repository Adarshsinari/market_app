import * as DialogPrimitive from '@radix-ui/react-dialog'
import { Building2, ChevronDown, Clock, FileText, Flame, GalleryHorizontal, LayoutGrid, LayoutPanelTop, Sparkles, Star, LayoutDashboard, LogOut, Menu, Package, Palette, ReceiptText, Tags, Users, X } from 'lucide-react'
import { useState } from 'react'
import { NavLink, Outlet, useLocation } from 'react-router-dom'

import { useAuth } from '@/lib/auth'
import { cn } from '@/lib/utils'

import { Button } from './ui/button'
import { Toaster } from './ui/toaster'

const dashboard = { to: '/admin/dashboard', label: 'Dashboard', icon: LayoutDashboard }

const storeLinks = [
  dashboard,
  { to: '/admin/products', label: 'Products', icon: Package },
  { to: '/admin/categories', label: 'Categories', icon: Tags },
  { to: '/admin/orders', label: 'Orders', icon: ReceiptText },
  { to: '/admin/customers', label: 'Customers', icon: Users },
  { to: '/admin/reviews', label: 'Reviews', icon: Star },
  {
    label: 'Store design',
    icon: LayoutPanelTop,
    children: [
      { to: '/admin/slider', label: 'Slider', icon: GalleryHorizontal },
      { to: '/admin/category-tiles', label: 'Categories', icon: LayoutGrid },
      { to: '/admin/best-sellers', label: 'Best sellers', icon: Flame },
      { to: '/admin/latest', label: 'Latest', icon: Clock },
      { to: '/admin/spotlight', label: 'Spotlight', icon: Sparkles },
      { to: '/admin/colours-logo', label: 'Colours & logo', icon: Palette },
    ],
  },
  { to: '/admin/policies', label: 'Policies', icon: FileText },
]

const superLinks = [dashboard, { to: '/admin/clients', label: 'Clients', icon: Building2 }]

type NavTo = { to: string; label: string; icon: typeof Package }
type NavGroup = { label: string; icon: typeof Package; children: NavTo[] }
type NavLinkItem = NavTo | NavGroup

const linkClass = ({ isActive }: { isActive: boolean }) =>
  cn('flex items-center gap-2 rounded-md px-3 py-2 text-sm', isActive ? 'bg-slate-900 text-white' : 'hover:bg-slate-100')

/** A parent menu item that folds its pages away. It starts open when one of its pages is the current one. */
function NavParent({ group, onNavigate }: { group: NavGroup; onNavigate?: () => void }) {
  const { pathname } = useLocation()
  const [open, setOpen] = useState(() => group.children.some((child) => pathname.startsWith(child.to)))
  const Icon = group.icon

  return (
    <div>
      <button
        type="button"
        aria-expanded={open}
        onClick={() => setOpen((value) => !value)}
        className="flex w-full items-center gap-2 rounded-md px-3 py-2 text-sm hover:bg-slate-100"
      >
        <Icon size={16} />
        {group.label}
        <ChevronDown size={14} className={cn('ml-auto transition-transform', open && 'rotate-180')} />
      </button>
      {open && (
        <div className="mt-1 ml-4 flex flex-col gap-1 border-l border-slate-200 pl-2">
          {group.children.map(({ to, label, icon: ChildIcon }) => (
            <NavLink key={to} to={to} onClick={onNavigate} className={linkClass}>
              <ChildIcon size={16} />
              {label}
            </NavLink>
          ))}
        </div>
      )}
    </div>
  )
}

function NavLinks({ links, onNavigate }: { links: NavLinkItem[]; onNavigate?: () => void }) {
  return (
    <nav aria-label="Admin" className="flex flex-col gap-1">
      {links.map((item) =>
        'children' in item ? (
          <NavParent key={item.label} group={item} onNavigate={onNavigate} />
        ) : (
          <NavLink key={item.to} to={item.to} onClick={onNavigate} className={linkClass}>
            <item.icon size={16} />
            {item.label}
          </NavLink>
        ),
      )}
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
            Log Out
          </Button>
        </header>

        <main className="flex-1 p-4 md:p-6">
          <Outlet />
        </main>
      </div>

      <Toaster />
    </div>
  )
}
