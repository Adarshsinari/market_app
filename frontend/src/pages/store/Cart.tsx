import { Trash2 } from 'lucide-react'
import { Link } from 'react-router-dom'

import { useCartCheck, type CartItem } from '@/api/orders'
import { FormError } from '@/components/Field'
import { Button } from '@/components/ui/button'
import { Select } from '@/components/ui/input'
import { useCart } from '@/lib/cart'
import { describeOptions } from '@/lib/format'
import { formatPrice } from '@/lib/money'

type Available = Extract<CartItem, { available: true }>

/** Why a cart line cannot be ordered as it is, or null when it can. */
export function lineProblem(item: CartItem | undefined, quantity: number) {
  if (!item) return null
  if (!item.available) return 'This item is no longer available.'
  if (item.max_quantity === 0) return 'Out of stock.'
  if (quantity > item.max_quantity) return `Only ${item.max_quantity} left.`
  return null
}

export function useCartLines() {
  const cart = useCart()
  const check = useCartCheck(cart.lines)
  const items = new Map((check.data ?? []).map((item) => [item.variant_id, item]))

  const lines = cart.lines.map((line) => ({ line, item: items.get(line.variant_id) }))
  const ready = !check.isPending && !check.isFetching

  const problems = lines.some(({ line, item }) => lineProblem(item, line.quantity) !== null)
  const subtotal = lines.reduce(
    (sum, { line, item }) => (item?.available ? sum + Number(item.price) * line.quantity : sum),
    0,
  )

  return { cart, check, lines, ready, problems, subtotal }
}

export function CartPage() {
  const { cart, check, lines, ready, problems, subtotal } = useCartLines()

  if (cart.lines.length === 0) {
    return (
      <div className="rounded-lg bg-white p-8 text-center">
        <p className="font-medium">Your cart is empty.</p>
        <Link to="/" className="text-sm underline">
          Continue shopping
        </Link>
      </div>
    )
  }

  return (
    <div className="mx-auto max-w-3xl space-y-4">
      <h1 className="text-2xl font-semibold">Your cart</h1>

      {check.isError && <FormError message="Could not load your cart. Please try again." />}

      <ul className="divide-y divide-slate-100 rounded-lg bg-white shadow-sm">
        {lines.map(({ line, item }) => {
          const problem = lineProblem(item, line.quantity)
          const available: Available | null = item?.available ? item : null

          return (
            <li key={line.variant_id} className="flex gap-4 p-4">
              <div className="size-20 shrink-0 overflow-hidden rounded bg-slate-100">
                {available?.image && <img src={available.image} alt="" className="size-full object-cover" />}
              </div>

              <div className="min-w-0 flex-1 space-y-1">
                {available ? (
                  <>
                    <Link to={`/p/${available.product_slug}`} className="font-medium hover:underline">
                      {available.product_name}
                    </Link>
                    <p className="text-sm text-slate-500">{describeOptions(available.options)}</p>
                    <p className="text-sm">{formatPrice(available.price)}</p>
                  </>
                ) : (
                  <p className="text-sm text-slate-500">{item ? 'Unavailable item' : 'Loading…'}</p>
                )}
                {problem && (
                  <p role="alert" className="text-sm text-red-600">
                    {problem}
                  </p>
                )}
              </div>

              <div className="flex flex-col items-end gap-2">
                {available && available.max_quantity > 0 && (
                  <Select
                    className="w-20"
                    aria-label="Quantity"
                    value={Math.min(line.quantity, available.max_quantity)}
                    onChange={(event) => cart.setQuantity(line.variant_id, Number(event.target.value))}
                  >
                    {Array.from({ length: available.max_quantity }, (_, index) => index + 1).map((count) => (
                      <option key={count} value={count}>
                        {count}
                      </option>
                    ))}
                  </Select>
                )}
                {available && <p className="text-sm font-medium">{formatPrice(Number(available.price) * line.quantity)}</p>}
                <Button variant="ghost" size="sm" aria-label="Remove from cart" onClick={() => cart.remove(line.variant_id)}>
                  <Trash2 size={14} />
                  Remove
                </Button>
              </div>
            </li>
          )
        })}
      </ul>

      <div className="flex items-center justify-between rounded-lg bg-white p-4 shadow-sm">
        <p className="text-lg font-semibold">Subtotal: {formatPrice(subtotal)}</p>
        {problems || !ready ? (
          <Button disabled>{problems ? 'Fix the items above to continue' : 'Checking…'}</Button>
        ) : (
          <Link
            to="/checkout"
            className="inline-flex h-9 items-center rounded-md bg-slate-900 px-4 text-sm font-medium text-white hover:bg-slate-700"
          >
            Checkout
          </Link>
        )}
      </div>
      <p className="text-xs text-slate-500">Delivery is by cash on delivery. Prices and stock are checked again when you place the order.</p>
    </div>
  )
}
