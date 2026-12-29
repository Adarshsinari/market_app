import { useState } from 'react'
import { Link, useParams } from 'react-router-dom'

import {
  STATUS_LABELS,
  useAdminOrder,
  useAdminOrders,
  useOrderAction,
  type Order,
  type OrderStatus,
} from '@/api/orders'
import { TableSkeletonRows, PageSkeleton } from '@/components/PageSkeleton'
import { ConfirmDialog } from '@/components/ConfirmDialog'
import { FormError } from '@/components/Field'
import { Thumb } from '@/components/Thumb'
import { StatusBadge } from '@/components/ui/badge'
import { Button } from '@/components/ui/button'
import { Input, Select } from '@/components/ui/input'
import { ApiError } from '@/lib/api'
import { describeOptions, formatDateTime } from '@/lib/format'
import { formatPrice } from '@/lib/money'

const PAGE_SIZE = 20

export function AdminOrdersPage() {
  const [status, setStatus] = useState('')
  const [q, setQ] = useState('')
  const [offset, setOffset] = useState(0)
  const orders = useAdminOrders({ status, q, limit: PAGE_SIZE, offset })
  const count = orders.data?.count ?? 0

  return (
    <div className="mx-auto w-full max-w-[100rem] space-y-5">
      <h1 className="text-2xl font-semibold">Orders</h1>

      <div className="flex flex-wrap gap-2">
        <Input
          className="w-full max-w-sm"
          placeholder="Order number, email or phone"
          aria-label="Search orders"
          value={q}
          onChange={(event) => {
            setQ(event.target.value)
            setOffset(0)
          }}
        />
        <Select
          className="w-44"
          aria-label="Status"
          value={status}
          onChange={(event) => {
            setStatus(event.target.value)
            setOffset(0)
          }}
        >
          <option value="">All statuses</option>
          {Object.entries(STATUS_LABELS).map(([value, label]) => (
            <option key={value} value={value}>
              {label}
            </option>
          ))}
        </Select>
      </div>

      {orders.isError && <FormError message="Could not load orders." />}

      <div className="overflow-x-auto rounded-lg bg-white shadow-sm">
        <table className="w-full text-left text-sm">
          <thead className="border-b border-slate-200 text-slate-500">
            <tr>
              <th className="px-5 py-3.5 font-medium">Order</th>
              <th className="px-5 py-3.5 font-medium">Placed</th>
              <th className="px-5 py-3.5 font-medium">Customer</th>
              <th className="px-5 py-3.5 font-medium">Status</th>
              <th className="px-5 py-3.5 font-medium">Payment</th>
              <th className="px-5 py-3.5 font-medium">Items</th>
              <th className="px-5 py-3.5 text-right font-medium">Total</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-slate-100">
            {orders.data?.data.map((order) => (
              <tr key={order.number} className="transition-colors hover:bg-slate-100">
                <td className="px-5 py-3.5">
                  <Link to={`/admin/orders/${order.number}`} className="font-medium hover:underline">
                    {order.reference}
                  </Link>
                </td>
                <td className="px-5 py-3.5">{formatDateTime(order.created_at)}</td>
                <td className="px-5 py-3.5">
                  {order.shipping_name}
                  <span className="block text-xs text-slate-500">{order.customer_email}</span>
                </td>
                <td className="px-5 py-3.5">
                  <StatusBadge status={order.status} />
                </td>
                <td className="px-5 py-3.5">
                  <StatusBadge status={order.payment_status} />
                </td>
                <td className="px-5 py-3.5">{order.item_count}</td>
                <td className="px-5 py-3.5 text-right">{formatPrice(order.total)}</td>
              </tr>
            ))}
            {orders.data && count === 0 && (
              <tr>
                <td colSpan={7} className="px-5 py-10 text-center text-slate-500">
                  No orders found.
                </td>
              </tr>
            )}
            {orders.isPending && <TableSkeletonRows columns={7} />}
          </tbody>
        </table>
      </div>

      {count > PAGE_SIZE && (
        <div className="flex items-center justify-end gap-3 text-sm">
          <span className="text-slate-600">
            {offset + 1}–{Math.min(offset + PAGE_SIZE, count)} of {count}
          </span>
          <Button variant="outline" size="sm" disabled={offset === 0} onClick={() => setOffset(Math.max(0, offset - PAGE_SIZE))}>
            Previous
          </Button>
          <Button variant="outline" size="sm" disabled={offset + PAGE_SIZE >= count} onClick={() => setOffset(offset + PAGE_SIZE)}>
            Next
          </Button>
        </div>
      )}
    </div>
  )
}

export function AdminOrderDetailPage() {
  const number = Number(useParams().number)
  const order = useAdminOrder(number)

  if (order.isPending) return <PageSkeleton />

  if (order.isError) {
    const missing = order.error instanceof ApiError && order.error.status === 404

    return (
      <div className="mx-auto w-full max-w-[100rem] space-y-5">
        <FormError message={missing ? 'Order not found.' : 'Could not load this order.'} />
        <Link to="/admin/orders" className="text-sm underline">
          Back To Orders
        </Link>
      </div>
    )
  }

  return <OrderEditor order={order.data} />
}

// What the next step is called, for each status that has one.
const NEXT_STEP: Partial<Record<OrderStatus, { status: OrderStatus; label: string }>> = {
  PLACED: { status: 'CONFIRMED', label: 'Confirm Order' },
  CONFIRMED: { status: 'SHIPPED', label: 'Mark As Shipped' },
  SHIPPED: { status: 'DELIVERED', label: 'Mark As Delivered' },
}

function OrderEditor({ order }: { order: Order }) {
  const action = useOrderAction(order.number)
  const [cancelling, setCancelling] = useState(false)

  const next = NEXT_STEP[order.status]
  const canCancel = next !== undefined
  const canMarkPaid = order.status !== 'CANCELLED' && order.payment_status === 'UNPAID'

  return (
    <div className="mx-auto w-full max-w-[100rem] space-y-5">
      <div className="flex flex-wrap items-center gap-3">
        <h1 className="text-2xl font-semibold">{order.reference}</h1>
        <StatusBadge status={order.status} />
        <StatusBadge status={order.payment_status} />
        <span className="text-sm text-slate-500">{formatDateTime(order.created_at)}</span>
        <Link to="/admin/orders" className="ml-auto text-sm underline">
          Back To Orders
        </Link>
      </div>

      <FormError message={action.error?.message ?? null} />

      <div className="flex flex-wrap gap-2">
        {next && (
          <Button disabled={action.isPending} onClick={() => action.mutate(next.status)}>
            {next.label}
          </Button>
        )}
        {canMarkPaid && (
          <Button variant="outline" disabled={action.isPending} onClick={() => action.mutate('MARK_PAID')}>
            Mark As Paid
          </Button>
        )}
        {canCancel && (
          <Button variant="outline" disabled={action.isPending} onClick={() => setCancelling(true)}>
            Cancel Order
          </Button>
        )}
      </div>

      <section className="rounded-lg bg-white p-6 shadow-sm">
        <table className="w-full text-left text-sm">
          <thead className="border-b border-slate-200 text-slate-500">
            <tr>
              <th className="py-3 pr-4 font-medium">Item</th>
              <th className="py-3 pr-4 font-medium">SKU</th>
              <th className="py-3 pr-4 font-medium">Price</th>
              <th className="py-3 pr-4 font-medium">Qty</th>
              <th className="py-3 pr-4 text-right font-medium">Total</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-slate-100">
            {order.items.map((item) => (
              <tr key={item.id} className="transition-colors hover:bg-slate-100">
                <td className="py-3 pr-4">
                  <div className="flex items-center gap-3">
                    <Thumb src={item.image} />
                    <div>
                      {item.product_name}
                      <span className="block text-xs text-slate-500">{describeOptions(item.options)}</span>
                    </div>
                  </div>
                </td>
                <td className="py-3 pr-4">{item.sku}</td>
                <td className="py-3 pr-4">{formatPrice(item.unit_price)}</td>
                <td className="py-3 pr-4">{item.quantity}</td>
                <td className="py-3 pr-4 text-right">{formatPrice(item.line_total)}</td>
              </tr>
            ))}
          </tbody>
        </table>
        <p className="mt-3 flex justify-between border-t border-slate-200 pt-3 font-semibold">
          <span>Total (cash on delivery)</span>
          <span>{formatPrice(order.total)}</span>
        </p>
      </section>

      <div className="grid gap-4 sm:grid-cols-2">
        <section className="rounded-lg bg-white p-6 text-sm shadow-sm">
          <h2 className="mb-2 font-semibold">Customer</h2>
          <p>{order.customer?.name ?? order.shipping_name}</p>
          <p>{order.customer?.email}</p>
          <p>{order.customer?.phone_number}</p>
        </section>

        <section className="rounded-lg bg-white p-6 text-sm shadow-sm">
          <h2 className="mb-2 font-semibold">Ship To</h2>
          <p>{order.shipping_name}</p>
          <p>{order.shipping_address_line1}</p>
          {order.shipping_address_line2 && <p>{order.shipping_address_line2}</p>}
          <p>
            {order.shipping_city}, {order.shipping_state} {order.shipping_pincode}
          </p>
          <p>{order.shipping_phone}</p>
          {order.note && <p className="mt-2 text-slate-500">Note: {order.note}</p>}
        </section>
      </div>

      <ConfirmDialog
        open={cancelling}
        onOpenChange={setCancelling}
        title={`Cancel ${order.reference}?`}
        description="The items go back into stock. This cannot be undone, and the customer sees the order as cancelled."
        confirmLabel="Cancel Order"
        busy={action.isPending}
        onConfirm={() => action.mutate('CANCELLED', { onSuccess: () => setCancelling(false) })}
      />
    </div>
  )
}
