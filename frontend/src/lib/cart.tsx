import { createContext, useContext, useEffect, useState, type ReactNode } from 'react'

export const MAX_QUANTITY = 20

export type CartLine = { variant_id: number; quantity: number }

type CartState = {
  lines: CartLine[]
  count: number
  add: (variantId: number, quantity: number) => void
  setQuantity: (variantId: number, quantity: number) => void
  remove: (variantId: number) => void
  clear: () => void
}

const STORAGE_KEY = 'market_cart'

const CartContext = createContext<CartState | null>(null)

function load(): CartLine[] {
  try {
    const parsed: unknown = JSON.parse(localStorage.getItem(STORAGE_KEY) ?? '[]')

    return Array.isArray(parsed)
      ? parsed.filter(
          (line): line is CartLine =>
            Number.isInteger(line?.variant_id) && Number.isInteger(line?.quantity) && line.quantity > 0,
        )
      : []
  } catch {
    return []
  }
}

/**
 * The shopping cart. It only remembers which variants and how many; prices
 * and stock are always looked up again, and checked once more when ordering.
 */
export function CartProvider({ children }: { children: ReactNode }) {
  const [lines, setLines] = useState<CartLine[]>(load)

  useEffect(() => {
    localStorage.setItem(STORAGE_KEY, JSON.stringify(lines))
  }, [lines])

  // Keeps several tabs in step.
  useEffect(() => {
    const onStorage = (event: StorageEvent) => {
      if (event.key === STORAGE_KEY) setLines(load())
    }

    window.addEventListener('storage', onStorage)
    return () => window.removeEventListener('storage', onStorage)
  }, [])

  const clamp = (quantity: number) => Math.min(MAX_QUANTITY, Math.max(1, Math.floor(quantity)))

  const state: CartState = {
    lines,
    count: lines.reduce((sum, line) => sum + line.quantity, 0),
    add: (variantId, quantity) =>
      setLines((current) =>
        current.some((line) => line.variant_id === variantId)
          ? current.map((line) =>
              line.variant_id === variantId ? { ...line, quantity: clamp(line.quantity + quantity) } : line,
            )
          : [...current, { variant_id: variantId, quantity: clamp(quantity) }],
      ),
    setQuantity: (variantId, quantity) =>
      setLines((current) =>
        current.map((line) => (line.variant_id === variantId ? { ...line, quantity: clamp(quantity) } : line)),
      ),
    remove: (variantId) => setLines((current) => current.filter((line) => line.variant_id !== variantId)),
    clear: () => setLines([]),
  }

  return <CartContext value={state}>{children}</CartContext>
}

export function useCart() {
  const context = useContext(CartContext)
  if (!context) throw new Error('useCart must be used inside CartProvider')
  return context
}
