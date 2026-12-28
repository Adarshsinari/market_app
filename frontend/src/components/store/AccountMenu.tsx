import { ChevronDown, LogOut, MapPin, Package, User } from 'lucide-react'
import { useEffect, useRef, useState } from 'react'
import { Link } from 'react-router-dom'

import { useCustomer } from '@/lib/customerAuth'

const itemClass = 'flex w-full items-center gap-2 px-3 py-2 text-left text-sm hover:bg-slate-100'

/** Profile icon on the right of the header, with the signed-in shopper's links. */
export function AccountMenu() {
  const { customer, signOut } = useCustomer()
  const [open, setOpen] = useState(false)
  const box = useRef<HTMLDivElement>(null)

  useEffect(() => {
    if (!open) return

    const close = (event: MouseEvent) => {
      if (!box.current?.contains(event.target as Node)) setOpen(false)
    }
    const escape = (event: KeyboardEvent) => {
      if (event.key === 'Escape') setOpen(false)
    }

    document.addEventListener('mousedown', close)
    document.addEventListener('keydown', escape)
    return () => {
      document.removeEventListener('mousedown', close)
      document.removeEventListener('keydown', escape)
    }
  }, [open])

  if (!customer) {
    return (
      <Link to="/login" className="flex h-10 items-center text-sm hover:underline sm:h-auto">
        Log in
      </Link>
    )
  }

  return (
    <div ref={box} className="relative">
      <button
        type="button"
        aria-label="Account menu"
        aria-haspopup="menu"
        aria-expanded={open}
        onClick={() => setOpen((value) => !value)}
        className="flex h-10 items-center gap-1 rounded-full px-2 hover:bg-slate-200 sm:h-auto sm:p-1"
      >
        <span className="flex h-7 w-7 items-center justify-center rounded-full bg-slate-900 text-white">
          <User size={16} />
        </span>
        <ChevronDown size={14} />
      </button>

      {open && (
        <div role="menu" className="absolute right-0 z-20 mt-2 w-56 overflow-hidden rounded-md border border-slate-200 bg-white py-1 shadow-lg">
          <p className="truncate border-b border-slate-100 px-3 py-2 text-xs text-slate-500">
            {customer.name || customer.email || customer.phone_number}
          </p>
          <Link role="menuitem" to="/account/profile" className={itemClass} onClick={() => setOpen(false)}>
            <User size={14} /> Profile
          </Link>
          <Link role="menuitem" to="/account/addresses" className={itemClass} onClick={() => setOpen(false)}>
            <MapPin size={14} /> Addresses
          </Link>
          <Link role="menuitem" to="/orders" className={itemClass} onClick={() => setOpen(false)}>
            <Package size={14} /> Orders
          </Link>
          <button
            type="button"
            role="menuitem"
            className={itemClass}
            onClick={() => {
              setOpen(false)
              void signOut()
            }}
          >
            <LogOut size={14} /> Log out
          </button>
        </div>
      )}
    </div>
  )
}
