import { zodResolver } from '@hookform/resolvers/zod'
import { useState } from 'react'
import { useForm } from 'react-hook-form'
import { z } from 'zod'

import type { Client, ClientCreatePayload } from '@/api/clients'
import { Field, FormError } from '@/components/Field'
import { Button } from '@/components/ui/button'
import { Input } from '@/components/ui/input'
import { applyServerErrors } from '@/lib/forms'

const base = {
  name: z.string().trim().min(1, 'Enter a name.').max(300),
  email: z.string().trim().email('Enter a valid email.'),
  domain: z
    .string()
    .trim()
    .min(1, 'Enter the domain.')
    .regex(/^[A-Za-z0-9.-]+$/, 'Use only the host name, such as shop.example.com (no http:// or port).'),
}

const createSchema = z.object({
  ...base,
  admin_name: z.string().trim().min(1, "Enter the admin's name.").max(300),
  admin_email: z.string().trim().email("Enter a valid email for the admin."),
})

const editSchema = z.object(base)

type Values = z.infer<typeof createSchema>

type Props = {
  /** Present when editing; the admin fields are only for a new client. */
  client?: Client
  onSubmit: (values: ClientCreatePayload) => Promise<unknown>
  onDone: () => void
}

export function ClientForm({ client, onSubmit, onDone }: Props) {
  const [problem, setProblem] = useState<string | null>(null)
  const editing = Boolean(client)

  const form = useForm<Values>({
    resolver: zodResolver(editing ? (editSchema as unknown as typeof createSchema) : createSchema),
    defaultValues: {
      name: client?.name ?? '',
      email: client?.email ?? '',
      domain: client?.domain ?? '',
      admin_name: '',
      admin_email: '',
    },
  })
  const errors = form.formState.errors

  const submit = form.handleSubmit(async (values) => {
    setProblem(null)

    try {
      await onSubmit(values)
      onDone()
    } catch (error) {
      setProblem(applyServerErrors(form, error))
    }
  })

  return (
    <form onSubmit={submit} className="space-y-3" noValidate>
      <Field label="Client name" htmlFor="c-name" error={errors.name?.message}>
        <Input id="c-name" {...form.register('name')} />
      </Field>
      <Field label="Client email" htmlFor="c-email" error={errors.email?.message}>
        <Input id="c-email" type="email" {...form.register('email')} />
      </Field>
      <Field
        label="Domain"
        htmlFor="c-domain"
        error={errors.domain?.message}
        hint="The store and its admin portal are reached on this domain."
      >
        <Input id="c-domain" placeholder="shop.example.com" {...form.register('domain')} />
      </Field>

      {!editing && (
        <>
          <p className="pt-2 text-sm font-medium">The client's admin (one per client)</p>
          <Field label="Admin name" htmlFor="a-name" error={errors.admin_name?.message}>
            <Input id="a-name" {...form.register('admin_name')} />
          </Field>
          <Field
            label="Admin email"
            htmlFor="a-email"
            error={errors.admin_email?.message}
            hint="They sign in with a code sent to this email."
          >
            <Input id="a-email" type="email" {...form.register('admin_email')} />
          </Field>
        </>
      )}

      <FormError message={problem} />

      <div className="flex justify-end gap-2 pt-2">
        <Button variant="outline" onClick={onDone}>
          Cancel
        </Button>
        <Button type="submit" disabled={form.formState.isSubmitting}>
          {form.formState.isSubmitting ? 'Saving…' : editing ? 'Save changes' : 'Create client'}
        </Button>
      </div>
    </form>
  )
}
