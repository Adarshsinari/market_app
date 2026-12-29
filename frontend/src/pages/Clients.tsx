import { Plus } from 'lucide-react'
import { useState } from 'react'
import { Link } from 'react-router-dom'

import { useClients, useCreateClient } from '@/api/clients'
import { PageSkeleton } from '@/components/PageSkeleton'
import { ClientForm } from '@/components/ClientForm'
import { FormError } from '@/components/Field'
import { StatusBadge } from '@/components/ui/badge'
import { Button } from '@/components/ui/button'
import { Dialog } from '@/components/ui/dialog'
import { Input, Select } from '@/components/ui/input'

export function ClientsPage() {
  const [q, setQ] = useState('')
  const [status, setStatus] = useState('')
  const [adding, setAdding] = useState(false)

  const clients = useClients({ q, status })
  const create = useCreateClient()

  return (
    <div className="mx-auto w-full max-w-[100rem] space-y-5">
      <div className="flex items-center justify-between">
        <h1 className="text-2xl font-semibold">Clients</h1>
        <Button onClick={() => setAdding(true)}>
          <Plus size={16} />
          Add Client
        </Button>
      </div>

      <div className="flex gap-3">
        <Input
          type="search"
          className="w-full max-w-sm"
          placeholder="Search name, email or domain"
          aria-label="Search clients"
          value={q}
          onChange={(event) => setQ(event.target.value)}
        />
        <Select className="w-40" aria-label="Status" value={status} onChange={(event) => setStatus(event.target.value)}>
          <option value="">All statuses</option>
          <option value="ACTIVE">Active</option>
          <option value="INACTIVE">Inactive</option>
        </Select>
      </div>

      {clients.isError && <FormError message="Could not load the clients." />}
      {clients.isPending && <PageSkeleton />}

      {clients.data && (
        <div className="overflow-x-auto rounded-lg bg-white shadow-sm">
          <table className="w-full text-left text-sm">
            <thead className="border-b border-slate-200 text-slate-500">
              <tr>
                <th className="px-5 py-3.5 font-medium">Client</th>
                <th className="px-5 py-3.5 font-medium">Domain</th>
                <th className="px-5 py-3.5 font-medium">Admin</th>
                <th className="px-5 py-3.5 text-right font-medium">Products</th>
                <th className="px-5 py-3.5 text-right font-medium">Orders</th>
                <th className="px-5 py-3.5 text-right font-medium">Customers</th>
                <th className="px-5 py-3.5 font-medium">Status</th>
              </tr>
            </thead>
            <tbody>
              {clients.data.map((client) => (
                <tr key={client.id} className="border-b border-slate-100 last:border-0 transition-colors hover:bg-slate-100">
                  <td className="px-5 py-3.5">
                    <Link to={`/admin/clients/${client.id}`} className="font-medium hover:underline">
                      {client.name}
                    </Link>
                    <p className="text-xs text-slate-500">{client.email}</p>
                  </td>
                  <td className="px-5 py-3.5">{client.domain}</td>
                  <td className="px-5 py-3.5">{client.admin?.email ?? '—'}</td>
                  <td className="px-5 py-3.5 text-right">{client.counts.products}</td>
                  <td className="px-5 py-3.5 text-right">{client.counts.orders}</td>
                  <td className="px-5 py-3.5 text-right">{client.counts.customers}</td>
                  <td className="px-5 py-3.5">
                    <StatusBadge status={client.status} />
                  </td>
                </tr>
              ))}
              {clients.data.length === 0 && (
                <tr>
                  <td colSpan={7} className="px-4 py-8 text-center text-slate-500">
                    No clients found.
                  </td>
                </tr>
              )}
            </tbody>
          </table>
        </div>
      )}

      <Dialog
        open={adding}
        onOpenChange={setAdding}
        title="Add Client"
        description="Creates the client and its admin. The admin can sign in on the domain right away."
      >
        {adding && <ClientForm onSubmit={(values) => create.mutateAsync(values)} onDone={() => setAdding(false)} />}
      </Dialog>
    </div>
  )
}
