import { ArrowLeft } from 'lucide-react'
import { Link, useParams } from 'react-router-dom'

import { useCustomerDetail } from '@/api/customers'
import { PageSkeleton } from '@/components/PageSkeleton'
import { AddressSummary } from '@/components/AddressFields'
import { FormError } from '@/components/Field'
import { StatusBadge } from '@/components/ui/badge'
import { formatDateTime } from '@/lib/format'
import { formatPrice } from '@/lib/money'

export function CustomerDetailPage() {
  const id = Number(useParams().id)
  const customer = useCustomerDetail(id)
  const data = customer.data

  return (
    <div className="mx-auto w-full max-w-[100rem] space-y-5">
      <Link to="/admin/customers" className="inline-flex items-center gap-1 text-sm text-slate-600 hover:underline">
        <ArrowLeft size={14} /> Customers
      </Link>

      {customer.isError && <FormError message="Could not load this customer." />}
      {customer.isPending && <PageSkeleton />}

      {data && (
        <>
          <div className="flex items-center gap-3">
            <h1 className="text-2xl font-semibold">{data.name || data.email || data.phone_number}</h1>
            <StatusBadge status={data.status} />
          </div>

          <div className="grid gap-5 sm:grid-cols-2">
            <section className="space-y-1 rounded-lg bg-white p-5 text-sm shadow-sm">
              <h2 className="font-medium">Details</h2>
              <p>{data.email ?? 'No email'}</p>
              <p>{data.phone_number ?? 'No phone number'}</p>
              <p className="text-slate-500">Joined {formatDateTime(data.created_at)}</p>
              <p className="text-slate-500">
                {data.last_login_at ? `Last signed in ${formatDateTime(data.last_login_at)}` : 'Has not signed in'}
              </p>
            </section>
            <section className="grid grid-cols-2 gap-5 rounded-lg bg-white p-5 shadow-sm">
              <div>
                <p className="text-sm text-slate-500">Orders</p>
                <p className="text-2xl font-semibold">{data.orders}</p>
              </div>
              <div>
                <p className="text-sm text-slate-500">Spent</p>
                <p className="text-2xl font-semibold">{formatPrice(data.spent)}</p>
                <p className="text-xs text-slate-500">Excludes cancelled orders</p>
              </div>
            </section>
          </div>

          <section className="rounded-lg bg-white p-5 shadow-sm">
            <h2 className="mb-3 font-medium">Recent Orders</h2>
            {data.recent_orders.length === 0 ? (
              <p className="text-sm text-slate-500">No orders yet.</p>
            ) : (
              <ul className="divide-y divide-slate-100 text-sm">
                {data.recent_orders.map((order) => (
                  <li key={order.number} className="flex items-center justify-between gap-3 py-2">
                    <div>
                      <Link to={`/admin/orders/${order.number}`} className="font-medium hover:underline">
                        {order.reference}
                      </Link>
                      <p className="text-xs text-slate-500">{formatDateTime(order.created_at)}</p>
                    </div>
                    <div className="flex items-center gap-3">
                      <span>{formatPrice(order.total)}</span>
                      <StatusBadge status={order.status} />
                    </div>
                  </li>
                ))}
              </ul>
            )}
          </section>

          <section className="rounded-lg bg-white p-5 shadow-sm">
            <h2 className="mb-3 font-medium">Saved Addresses</h2>
            {data.addresses.length === 0 ? (
              <p className="text-sm text-slate-500">None saved.</p>
            ) : (
              <ul className="grid gap-5 sm:grid-cols-2">
                {data.addresses.map((address) => (
                  <li key={address.id} className="space-y-1">
                    {address.is_default && (
                      <span className="rounded-full bg-green-100 px-2 py-0.5 text-xs font-medium text-green-800">Default</span>
                    )}
                    <AddressSummary address={address} />
                  </li>
                ))}
              </ul>
            )}
          </section>
        </>
      )}
    </div>
  )
}
