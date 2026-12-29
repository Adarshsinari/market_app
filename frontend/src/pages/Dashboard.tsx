import type { ReactNode } from 'react'
import { Link } from 'react-router-dom'

import { useDashboard, type AdminDashboard, type SuperDashboard } from '@/api/dashboard'
import { STATUS_LABELS, type OrderStatus } from '@/api/orders'
import { PageSkeleton } from '@/components/PageSkeleton'
import { FormError } from '@/components/Field'
import { StatusBadge } from '@/components/ui/badge'
import { formatDateTime } from '@/lib/format'
import { formatPrice } from '@/lib/money'

function Stat({ label, value, to, note }: { label: string; value: ReactNode; to?: string; note?: string }) {
  const body = (
    <div className="rounded-lg bg-white p-5 shadow-sm">
      <p className="text-sm text-slate-500">{label}</p>
      <p className="text-2xl font-semibold">{value}</p>
      {note && <p className="text-xs text-slate-500">{note}</p>}
    </div>
  )

  return to ? (
    <Link to={to} className="block hover:opacity-80">
      {body}
    </Link>
  ) : (
    body
  )
}

function Panel({ title, children }: { title: string; children: ReactNode }) {
  return (
    <section className="rounded-lg bg-white p-5 shadow-sm">
      <h2 className="mb-3 font-medium">{title}</h2>
      {children}
    </section>
  )
}

function AdminView({ data }: { data: AdminDashboard }) {
  const statuses = Object.keys(STATUS_LABELS) as OrderStatus[]

  return (
    <>
      <div className="grid gap-5 sm:grid-cols-2 lg:grid-cols-4">
        <Stat label="Sales" value={formatPrice(Number(data.sales))} note="Excludes cancelled orders" />
        <Stat label="Orders" value={data.orders_total} to="/admin/orders" />
        <Stat label="Active products" value={data.products} to="/admin/products" />
        <Stat label="Customers" value={data.customers} />
      </div>

      <div className="grid gap-5 lg:grid-cols-2">
        <Panel title="Orders By Status">
          <ul className="space-y-2 text-sm">
            {statuses.map((status) => (
              <li key={status} className="flex items-center justify-between">
                <StatusBadge status={status} />
                <span className="font-medium">{data.orders[status]}</span>
              </li>
            ))}
          </ul>
          {data.low_stock > 0 && (
            <p className="mt-4 rounded-md bg-amber-50 px-3 py-2 text-sm text-amber-800">
              {data.low_stock} active variant{data.low_stock === 1 ? '' : 's'} with {data.low_stock_limit} or fewer in stock.
            </p>
          )}
        </Panel>

        <Panel title="Recent Orders">
          {data.recent_orders.length === 0 ? (
            <p className="text-sm text-slate-500">No orders yet.</p>
          ) : (
            <ul className="divide-y divide-slate-100 text-sm">
              {data.recent_orders.map((order) => (
                <li key={order.number} className="flex items-center justify-between gap-3 py-2">
                  <div>
                    <Link to={`/admin/orders/${order.number}`} className="font-medium hover:underline">
                      ORD-{order.number}
                    </Link>
                    <p className="text-xs text-slate-500">
                      {order.name} · {formatDateTime(order.created_at)}
                    </p>
                  </div>
                  <div className="flex items-center gap-3">
                    <span>{formatPrice(Number(order.total))}</span>
                    <StatusBadge status={order.status} />
                  </div>
                </li>
              ))}
            </ul>
          )}
        </Panel>
      </div>
    </>
  )
}

function SuperView({ data }: { data: SuperDashboard }) {
  return (
    <>
      <div className="grid gap-5 sm:grid-cols-2 lg:grid-cols-4">
        <Stat
          label="Clients"
          value={data.clients.active + data.clients.inactive}
          to="/admin/clients"
          note={`${data.clients.active} active, ${data.clients.inactive} inactive`}
        />
        <Stat label="Products" value={data.products} note="All clients" />
        <Stat label="Orders" value={data.orders} note="All clients" />
        <Stat label="Customers" value={data.customers} note="All clients" />
      </div>

      <Panel title="Newest Clients">
        <ul className="divide-y divide-slate-100 text-sm">
          {data.recent_clients.map((client) => (
            <li key={client.id} className="flex items-center justify-between gap-3 py-2">
              <div>
                <Link to={`/admin/clients/${client.id}`} className="font-medium hover:underline">
                  {client.name}
                </Link>
                <p className="text-xs text-slate-500">
                  {client.domain} · added {formatDateTime(client.created_at)}
                </p>
              </div>
              <StatusBadge status={client.status} />
            </li>
          ))}
        </ul>
      </Panel>
    </>
  )
}

export function DashboardPage() {
  const dashboard = useDashboard()
  const data = dashboard.data

  return (
    <div className="mx-auto w-full max-w-[100rem] space-y-5">
      <h1 className="text-2xl font-semibold">Dashboard</h1>

      {dashboard.isError && <FormError message="Could not load the dashboard." />}
      {dashboard.isPending && <PageSkeleton />}

      {data?.role === 'ADMIN' && <AdminView data={data} />}
      {data?.role === 'SUPER_USER' && <SuperView data={data} />}
    </div>
  )
}
