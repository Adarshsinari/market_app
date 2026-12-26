import { zodResolver } from '@hookform/resolvers/zod'
import { Pencil, Plus, Trash2 } from 'lucide-react'
import { useState } from 'react'
import { useForm } from 'react-hook-form'
import { z } from 'zod'

import { useAddresses, useDeleteAddress, useSaveAddress, type SavedAddress } from '@/api/addresses'
import { AddressFields, AddressSummary, addressSchema, emptyAddress } from '@/components/AddressFields'
import { ConfirmDialog } from '@/components/ConfirmDialog'
import { FormError } from '@/components/Field'
import { Button } from '@/components/ui/button'
import { Dialog } from '@/components/ui/dialog'
import { applyServerErrors } from '@/lib/forms'

const schema = addressSchema.extend({ is_default: z.boolean() })

type FormValues = z.infer<typeof schema>

const MAX_ADDRESSES = 10

export function AddressesPage() {
  const addresses = useAddresses()
  const remove = useDeleteAddress()
  const [editing, setEditing] = useState<SavedAddress | 'new' | null>(null)
  const [removing, setRemoving] = useState<SavedAddress | null>(null)
  const [problem, setProblem] = useState<string | null>(null)

  const list = addresses.data ?? []

  return (
    <div className="mx-auto max-w-3xl space-y-4">
      <div className="flex items-center justify-between">
        <h1 className="text-2xl font-semibold">Your addresses</h1>
        <Button disabled={list.length >= MAX_ADDRESSES} onClick={() => setEditing('new')}>
          <Plus size={16} />
          Add address
        </Button>
      </div>

      {addresses.isError && <FormError message="Could not load your addresses." />}
      {addresses.isPending && <p className="text-sm text-slate-500">Loading…</p>}
      <FormError message={problem} />
      {addresses.data && list.length === 0 && (
        <p className="rounded-lg bg-white p-8 text-center text-slate-600">
          You have no saved addresses. Add one to check out faster.
        </p>
      )}
      {list.length >= MAX_ADDRESSES && <p className="text-sm text-slate-500">You can save up to {MAX_ADDRESSES} addresses.</p>}

      <ul className="grid gap-3 sm:grid-cols-2">
        {list.map((address) => (
          <li key={address.id} className="flex flex-col justify-between gap-3 rounded-lg bg-white p-4 shadow-sm">
            <div className="space-y-2">
              {address.is_default && (
                <span className="rounded-full bg-green-100 px-2 py-0.5 text-xs font-medium text-green-800">Default</span>
              )}
              <AddressSummary address={address} />
            </div>
            <div className="flex flex-wrap gap-1">
              {!address.is_default && <MakeDefaultButton address={address} onError={setProblem} />}
              <Button variant="ghost" size="sm" aria-label={`Edit address for ${address.name}`} onClick={() => setEditing(address)}>
                <Pencil size={14} />
                Edit
              </Button>
              <Button variant="ghost" size="sm" aria-label={`Remove address for ${address.name}`} onClick={() => setRemoving(address)}>
                <Trash2 size={14} />
                Remove
              </Button>
            </div>
          </li>
        ))}
      </ul>

      {editing && (
        <AddressDialog
          address={editing === 'new' ? undefined : editing}
          isFirst={list.length === 0}
          onClose={() => setEditing(null)}
        />
      )}

      <ConfirmDialog
        open={removing !== null}
        onOpenChange={(open) => {
          if (!open) {
            setRemoving(null)
            remove.reset()
          }
        }}
        title="Remove this address?"
        description="Orders you have already placed keep their delivery address."
        confirmLabel="Remove"
        busy={remove.isPending}
        error={remove.error?.message}
        onConfirm={() => {
          if (removing) remove.mutate(removing.id, { onSuccess: () => setRemoving(null) })
        }}
      />
    </div>
  )
}

function MakeDefaultButton({ address, onError }: { address: SavedAddress; onError: (message: string | null) => void }) {
  const save = useSaveAddress(address.id)

  return (
    <Button
      variant="ghost"
      size="sm"
      disabled={save.isPending}
      onClick={() => {
        onError(null)
        save.mutate({ is_default: true }, { onError: (error) => onError(error.message) })
      }}
    >
      Make default
    </Button>
  )
}

function AddressDialog({ address, isFirst, onClose }: { address?: SavedAddress; isFirst: boolean; onClose: () => void }) {
  const save = useSaveAddress(address?.id)
  const [formError, setFormError] = useState<string | null>(null)

  const form = useForm<FormValues>({
    resolver: zodResolver(schema),
    defaultValues: address ? { ...address } : { ...emptyAddress, is_default: isFirst },
  })

  const submit = form.handleSubmit(async (values) => {
    setFormError(null)

    try {
      // The default is changed with "Make default", so an existing default is not sent as false.
      await save.mutateAsync(address?.is_default ? { ...values, is_default: undefined } : values)
      onClose()
    } catch (error) {
      setFormError(applyServerErrors(form, error))
    }
  })

  return (
    <Dialog open onOpenChange={(open) => !open && onClose()} title={address ? 'Edit address' : 'Add address'}>
      <form onSubmit={submit} className="space-y-3" noValidate>
        <AddressFields form={form} prefix="book" />
        {!address?.is_default && (
          <label className="flex items-center gap-2 text-sm">
            <input type="checkbox" {...form.register('is_default')} />
            Use as my default address
          </label>
        )}
        <FormError message={formError} />
        <div className="flex justify-end gap-2 pt-2">
          <Button variant="outline" onClick={onClose}>
            Cancel
          </Button>
          <Button type="submit" disabled={save.isPending}>
            Save
          </Button>
        </div>
      </form>
    </Dialog>
  )
}
