import { zodResolver } from '@hookform/resolvers/zod'
import { useState } from 'react'
import { useForm, useWatch } from 'react-hook-form'
import { z } from 'zod'

import type { AdminPayload, Client } from '@/api/clients'
import { Field, FormError } from '@/components/Field'
import { Button } from '@/components/ui/button'
import { Input } from '@/components/ui/input'
import { applyServerErrors } from '@/lib/forms'

const schema = z.object({
  name: z.string().trim().min(1, "Enter the admin's name.").max(300),
  email: z.string().trim().email('Enter a valid email.'),
})

type Values = z.infer<typeof schema>

type Props = {
  admin: NonNullable<Client['admin']>
  onSubmit: (values: AdminPayload) => Promise<unknown>
  onDone: () => void
}

export function ClientAdminForm({ admin, onSubmit, onDone }: Props) {
  const [problem, setProblem] = useState<string | null>(null)
  const form = useForm<Values>({
    resolver: zodResolver(schema),
    defaultValues: { name: admin.name, email: admin.email },
  })
  const errors = form.formState.errors
  const emailChanged = (useWatch({ control: form.control, name: 'email' }) ?? '').trim().toLowerCase() !== admin.email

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
      <Field label="Admin Name" htmlFor="ad-name" error={errors.name?.message}>
        <Input id="ad-name" {...form.register('name')} />
      </Field>
      <Field
        label="Admin Email"
        htmlFor="ad-email"
        error={errors.email?.message}
        hint={emailChanged ? 'They will be signed out and must sign in with the new email.' : undefined}
      >
        <Input id="ad-email" type="email" {...form.register('email')} />
      </Field>

      <FormError message={problem} />

      <div className="flex justify-end gap-2 pt-2">
        <Button variant="outline" onClick={onDone}>
          Cancel
        </Button>
        <Button type="submit" disabled={form.formState.isSubmitting}>
          {form.formState.isSubmitting ? 'Saving…' : 'Save Admin'}
        </Button>
      </div>
    </form>
  )
}
