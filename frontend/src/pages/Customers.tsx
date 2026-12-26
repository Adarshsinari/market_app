import { useState } from 'react'
import { Link } from 'react-router-dom'

import { useCustomers } from '@/api/customers'
import { FormError } from '@/components/Field'
import { StatusBadge } from '@/components/ui/badge'
import { Button } from '@/components/ui/button'
import { Input, Select } from '@/components/ui/input'
import { formatDateTime } from '@/lib/format'
import { formatPrice } from '@/lib/money'

const PAGE_SIZE = 20

export function CustomersPage() {
  const [q, setQ] = useState('')
  const [status, setStatus] = useState('')
  const [offset, setOffset] = useState(0)
  const customers = useCustomers({ q, status, limit: PAGE_SIZE, offset })
  const count = customers.data?.count ?? 0

  return (
    <div className="mx-auto max-w-6xl space-y-4">
      <h1 className="text-2xl font-semibold">Customers</h1>

      <div className="flex flex-wrap gap-2">
        <Input
          className="max-w-xs"
          placeholder="Name, email or phone"
          aria-label="Search customers"
          value={q}
          onChange={(event) => {
            setQ(event.target.value)
            setOffset(0)
          }}
        />
        <Select
          className="w-40"
          aria-label="Status"
          value={status}
          onChange={(event) => {
            setStatus(event.target.value)
            setOffset(0)
          }}
        >
          <option value="">All statuses</option>
          <option value="ACTIVE">Active</option>
          <option value="INACTIVE">Inactive</option>
        </Select>
      </div>

      {customers.isError && <FormError message="Could not load customers." />}

      <div className="overflow-x-auto rounded-lg bg-white shadow-sm">
        <table className="w-full text-left text-sm">
          <thead className="border-b border-slate-200 text-slate-500">
            <tr>
              <th className="px-4 py-2 font-medium">Customer</th>
              <th className="px-4 py-2 font-medium">Phone</th>
              <th className="px-4 py-2 font-medium">Joined</th>
              <th className="px-4 py-2 font-medium">Status</th>
              <th className="px-4 py-2 text-right font-medium">Orders</th>
              <th className="px-4 py-2 text-right font-medium">Spent</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-slate-100">
            {customers.data?.data.map((customer) => (
              <tr key={customer.id} className="hover:bg-slate-50">
                <td className="px-4 py-2">
                  <Link to={`/admin/customers/${customer.id}`} className="font-medium hover:underline">
                    {customer.name || customer.email || customer.phone_number}
                  </Link>
                  {customer.name && <span className="block text-xs text-slate-500">{customer.email}</span>}
                </td>
                <td className="px-4 py-2">{customer.phone_number ?? '—'}</td>
                <td className="px-4 py-2">{formatDateTime(customer.created_at)}</td>
                <td className="px-4 py-2">
                  <StatusBadge status={customer.status} />
                </td>
                <td className="px-4 py-2 text-right">{customer.orders}</td>
                <td className="px-4 py-2 text-right">{formatPrice(customer.spent)}</td>
              </tr>
            ))}
            {customers.data && count === 0 && (
              <tr>
                <td colSpan={6} className="px-4 py-8 text-center text-slate-500">
                  No customers found.
                </td>
              </tr>
            )}
            {customers.isPending && (
              <tr>
                <td colSpan={6} className="px-4 py-8 text-center text-slate-500">
                  Loading…
                </td>
              </tr>
            )}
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
