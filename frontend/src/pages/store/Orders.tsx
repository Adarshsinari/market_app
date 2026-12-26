import { useState } from 'react'
import { Link, useLocation, useParams } from 'react-router-dom'

import { STATUS_LABELS, useCancelMyOrder, useMyOrder, useMyOrders, type Order } from '@/api/orders'
import { ConfirmDialog } from '@/components/ConfirmDialog'
import { FormError } from '@/components/Field'
import { Thumb } from '@/components/Thumb'
import { StatusBadge } from '@/components/ui/badge'
import { Button } from '@/components/ui/button'
import { ApiError } from '@/lib/api'
import { describeOptions, formatDateTime } from '@/lib/format'
import { formatPrice } from '@/lib/money'

const PAGE_SIZE = 10

export function OrdersPage() {
  const [offset, setOffset] = useState(0)
  const orders = useMyOrders(offset, PAGE_SIZE)
  const count = orders.data?.count ?? 0

  return (
    <div className="mx-auto max-w-3xl space-y-4">
      <h1 className="text-2xl font-semibold">Your orders</h1>

      {orders.isError && <FormError message="Could not load your orders." />}
      {orders.isPending && <p className="text-sm text-slate-500">Loading…</p>}
      {orders.data && count === 0 && (
        <p className="rounded-lg bg-white p-8 text-center text-slate-600">
          You have not placed any orders yet.{' '}
          <Link to="/" className="underline">
            Start shopping
          </Link>
        </p>
      )}

      <ul className="divide-y divide-slate-100 rounded-lg bg-white shadow-sm empty:hidden">
        {orders.data?.data.map((order) => (
          <li key={order.number}>
            <Link to={`/orders/${order.number}`} className="flex items-center gap-4 p-4 hover:bg-slate-50">
              <div className="flex w-24 shrink-0 -space-x-3">
                {order.thumbnails.map((src) => (
                  <Thumb key={src} src={src} className="size-10 border-2 border-white" />
                ))}
              </div>
              <div className="flex-1">
                <p className="font-medium">{order.reference}</p>
                <p className="text-xs text-slate-500">
                  {formatDateTime(order.created_at)} · {order.item_count} {order.item_count === 1 ? 'item' : 'items'}
                </p>
              </div>
              <StatusBadge status={order.status} />
              <span className="w-28 text-right font-medium">{formatPrice(order.total)}</span>
            </Link>
          </li>
        ))}
      </ul>

      {count > PAGE_SIZE && (
        <div className="flex items-center justify-center gap-3 text-sm">
          <Button variant="outline" size="sm" disabled={offset === 0} onClick={() => setOffset(Math.max(0, offset - PAGE_SIZE))}>
            Previous
          </Button>
          <span className="text-slate-600">
            {offset + 1}–{Math.min(offset + PAGE_SIZE, count)} of {count}
          </span>
          <Button variant="outline" size="sm" disabled={offset + PAGE_SIZE >= count} onClick={() => setOffset(offset + PAGE_SIZE)}>
            Next
          </Button>
        </div>
      )}
    </div>
  )
}

export function OrderDetailPage() {
  const number = Number(useParams().number)
  const placed = (useLocation().state as { placed?: boolean } | null)?.placed
  const order = useMyOrder(number)

  if (order.isPending) return <p className="text-sm text-slate-500">Loading…</p>

  if (order.isError) {
    const missing = order.error instanceof ApiError && order.error.status === 404

    return (
      <div className="rounded-lg bg-white p-8 text-center">
        <p className="font-medium">{missing ? 'We could not find this order.' : 'Could not load this order.'}</p>
        <Link to="/orders" className="text-sm underline">
          Back to your orders
        </Link>
      </div>
    )
  }

  return <OrderView order={order.data} placed={placed} />
}

function OrderView({ order, placed }: { order: Order; placed?: boolean }) {
  const cancel = useCancelMyOrder(order.number)
  const [cancelling, setCancelling] = useState(false)
  const canCancel = order.status === 'PLACED' || order.status === 'CONFIRMED'

  return (
    <div className="mx-auto max-w-3xl space-y-4">
      {placed && (
        <p role="status" className="rounded-lg bg-green-50 p-4 text-green-800">
          Thank you! Your order {order.reference} has been placed. Please keep the amount ready to pay on delivery.
        </p>
      )}

      <div className="flex flex-wrap items-center gap-3">
        <h1 className="text-2xl font-semibold">{order.reference}</h1>
        <StatusBadge status={order.status} />
        <span className="text-sm text-slate-500">{formatDateTime(order.created_at)}</span>
        <Link to="/orders" className="ml-auto text-sm underline">
          All orders
        </Link>
      </div>

      <section className="rounded-lg bg-white p-6 shadow-sm">
        <table className="w-full text-left text-sm">
          <thead className="border-b border-slate-200 text-slate-500">
            <tr>
              <th className="py-2 font-medium">Item</th>
              <th className="py-2 font-medium">Price</th>
              <th className="py-2 font-medium">Qty</th>
              <th className="py-2 text-right font-medium">Total</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-slate-100">
            {order.items.map((item) => (
              <tr key={item.id}>
                <td className="py-2">
                  <div className="flex items-center gap-3">
                    <Thumb src={item.image} />
                    <div>
                      {item.product_name}
                      <span className="block text-xs text-slate-500">{describeOptions(item.options)}</span>
                    </div>
                  </div>
                </td>
                <td className="py-2">{formatPrice(item.unit_price)}</td>
                <td className="py-2">{item.quantity}</td>
                <td className="py-2 text-right">{formatPrice(item.line_total)}</td>
              </tr>
            ))}
          </tbody>
        </table>
        <p className="mt-3 flex justify-between border-t border-slate-200 pt-3 font-semibold">
          <span>Total</span>
          <span>{formatPrice(order.total)}</span>
        </p>
      </section>

      <div className="grid gap-4 sm:grid-cols-2">
        <section className="rounded-lg bg-white p-6 text-sm shadow-sm">
          <h2 className="mb-2 font-semibold">Delivering to</h2>
          <p>{order.shipping_name}</p>
          <p>{order.shipping_address_line1}</p>
          {order.shipping_address_line2 && <p>{order.shipping_address_line2}</p>}
          <p>
            {order.shipping_city}, {order.shipping_state} {order.shipping_pincode}
          </p>
          <p>{order.shipping_phone}</p>
          {order.note && <p className="mt-2 text-slate-500">Note: {order.note}</p>}
        </section>

        <section className="space-y-2 rounded-lg bg-white p-6 text-sm shadow-sm">
          <h2 className="font-semibold">Payment</h2>
          <p>Cash on delivery</p>
          <StatusBadge status={order.payment_status} />
          <p className="text-slate-500">Status: {STATUS_LABELS[order.status]}</p>
        </section>
      </div>

      {canCancel && (
        <Button variant="outline" onClick={() => setCancelling(true)}>
          Cancel order
        </Button>
      )}

      <ConfirmDialog
        open={cancelling}
        onOpenChange={(open) => {
          setCancelling(open)
          if (!open) cancel.reset()
        }}
        title={`Cancel ${order.reference}?`}
        description="The items go back into stock. This cannot be undone."
        confirmLabel="Cancel order"
        busy={cancel.isPending}
        error={cancel.error?.message}
        onConfirm={() => cancel.mutate(undefined, { onSuccess: () => setCancelling(false) })}
      />
    </div>
  )
}
