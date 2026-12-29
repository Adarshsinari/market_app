import { ArrowLeft, Pencil } from 'lucide-react'
import { useState } from 'react'
import { Link, useParams } from 'react-router-dom'

import { useClient, useEditClient, useSetClientActive, useUpdateClientAdmin } from '@/api/clients'
import { PageSkeleton } from '@/components/PageSkeleton'
import { ClientAdminForm } from '@/components/ClientAdminForm'
import { ClientForm } from '@/components/ClientForm'
import { ConfirmDialog } from '@/components/ConfirmDialog'
import { FormError } from '@/components/Field'
import { StatusBadge } from '@/components/ui/badge'
import { Button } from '@/components/ui/button'
import { Dialog } from '@/components/ui/dialog'
import { ApiError } from '@/lib/api'
import { formatDateTime } from '@/lib/format'

export function ClientDetailPage() {
  const id = Number(useParams().id)
  const client = useClient(id)
  const edit = useEditClient(id)
  const setActive = useSetClientActive(id)
  const updateAdmin = useUpdateClientAdmin(id)
  const [editingAdmin, setEditingAdmin] = useState(false)
  const [togglingAdmin, setTogglingAdmin] = useState(false)
  const [editing, setEditing] = useState(false)
  const [toggling, setToggling] = useState(false)

  const data = client.data

  return (
    <div className="mx-auto w-full max-w-[100rem] space-y-5">
      <Link to="/admin/clients" className="inline-flex items-center gap-1 text-sm text-slate-600 hover:underline">
        <ArrowLeft size={14} /> Clients
      </Link>

      {client.isError && <FormError message="Could not load this client." />}
      {client.isPending && <PageSkeleton />}

      {data && (
        <>
          <div className="flex items-center justify-between gap-3">
            <div className="flex items-center gap-3">
              <h1 className="text-2xl font-semibold">{data.name}</h1>
              <StatusBadge status={data.status} />
            </div>
            <div className="flex gap-2">
              <Button variant="outline" onClick={() => setEditing(true)}>
                <Pencil size={14} /> Edit
              </Button>
              <Button
                variant={data.status === 'ACTIVE' ? 'destructive' : 'default'}
                onClick={() => setToggling(true)}
              >
                {data.status === 'ACTIVE' ? 'Deactivate' : 'Activate'}
              </Button>
            </div>
          </div>

          <dl className="grid gap-5 rounded-lg bg-white p-5 shadow-sm sm:grid-cols-3">
            {(
              [
                ['Products', data.counts.products],
                ['Orders', data.counts.orders],
                ['Customers', data.counts.customers],
              ] as const
            ).map(([label, value]) => (
              <div key={label}>
                <dt className="text-sm text-slate-500">{label}</dt>
                <dd className="text-2xl font-semibold">{value}</dd>
              </div>
            ))}
          </dl>

          <div className="grid gap-5 sm:grid-cols-2">
            <section className="space-y-1 rounded-lg bg-white p-5 text-sm shadow-sm">
              <h2 className="font-medium">Client</h2>
              <p>{data.email}</p>
              <p>{data.domain}</p>
              <p className="text-slate-500">Added {formatDateTime(data.created_at)}</p>
            </section>
            <section className="space-y-1 rounded-lg bg-white p-5 text-sm shadow-sm">
              <div className="flex items-center justify-between">
                <h2 className="font-medium">Admin</h2>
                {data.admin && <StatusBadge status={data.admin.status} />}
              </div>
              {data.admin ? (
                <>
                  <p>{data.admin.name}</p>
                  <p>{data.admin.email}</p>
                  <p className="text-slate-500">
                    {data.admin.last_login_at ? `Last signed in ${formatDateTime(data.admin.last_login_at)}` : 'Has not signed in yet'}
                  </p>
                  <div className="flex gap-2 pt-2">
                    <Button variant="outline" size="sm" onClick={() => setEditingAdmin(true)}>
                      <Pencil size={12} /> Edit
                    </Button>
                    <Button variant="outline" size="sm" onClick={() => setTogglingAdmin(true)}>
                      {data.admin.status === 'ACTIVE' ? 'Switch off' : 'Switch on'}
                    </Button>
                  </div>
                </>
              ) : (
                <p className="text-slate-500">No admin.</p>
              )}
            </section>
          </div>

          <Dialog open={editing} onOpenChange={setEditing} title="Edit Client">
            {editing && (
              <ClientForm client={data} onSubmit={(values) => edit.mutateAsync(values)} onDone={() => setEditing(false)} />
            )}
          </Dialog>

          {data.admin && (
            <>
              <Dialog open={editingAdmin} onOpenChange={setEditingAdmin} title="Edit Admin">
                {editingAdmin && (
                  <ClientAdminForm
                    admin={data.admin}
                    onSubmit={(values) => updateAdmin.mutateAsync(values)}
                    onDone={() => setEditingAdmin(false)}
                  />
                )}
              </Dialog>

              <ConfirmDialog
                open={togglingAdmin}
                onOpenChange={setTogglingAdmin}
                title={data.admin.status === 'ACTIVE' ? 'Switch This Admin Off?' : 'Switch This Admin On?'}
                description={
                  data.admin.status === 'ACTIVE'
                    ? 'They are signed out and cannot sign in until you switch them on again. The store stays online.'
                    : 'They can sign in again with an email code.'
                }
                confirmLabel={data.admin.status === 'ACTIVE' ? 'Switch off' : 'Switch on'}
                busy={updateAdmin.isPending}
                error={updateAdmin.error instanceof ApiError ? updateAdmin.error.message : null}
                onConfirm={() =>
                  updateAdmin.mutate(
                    { status: data.admin?.status === 'ACTIVE' ? 'INACTIVE' : 'ACTIVE' },
                    { onSuccess: () => setTogglingAdmin(false) },
                  )
                }
              />
            </>
          )}

          <ConfirmDialog
            open={toggling}
            onOpenChange={setToggling}
            title={data.status === 'ACTIVE' ? 'Deactivate This Client?' : 'Activate This Client?'}
            description={
              data.status === 'ACTIVE'
                ? 'Its store and admin login go offline. Nothing is deleted, and you can activate it again.'
                : 'Its store and admin login come back online.'
            }
            confirmLabel={data.status === 'ACTIVE' ? 'Deactivate' : 'Activate'}
            busy={setActive.isPending}
            error={setActive.error instanceof ApiError ? setActive.error.message : null}
            onConfirm={() => setActive.mutate(data.status !== 'ACTIVE', { onSuccess: () => setToggling(false) })}
          />
        </>
      )}
    </div>
  )
}
