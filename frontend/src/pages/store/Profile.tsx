import { zodResolver } from '@hookform/resolvers/zod'
import { useState } from 'react'
import { useForm } from 'react-hook-form'
import { z } from 'zod'

import { updateProfile } from '@/api/customerAuth'
import { Field, FormError } from '@/components/Field'
import { Button } from '@/components/ui/button'
import { Input } from '@/components/ui/input'
import { useCustomer } from '@/lib/customerAuth'
import { applyServerErrors } from '@/lib/forms'

const schema = z.object({
  name: z.string().trim().max(150, 'Use at most 150 characters.'),
  phone_number: z.string().trim(),
})

type FormValues = z.infer<typeof schema>

export function ProfilePage() {
  const { customer, updateCustomer } = useCustomer()
  const [problem, setProblem] = useState<string | null>(null)
  const [saved, setSaved] = useState(false)

  const form = useForm<FormValues>({
    resolver: zodResolver(schema),
    defaultValues: { name: customer?.name ?? '', phone_number: customer?.phone_number ?? '' },
  })

  const submit = form.handleSubmit(async (values) => {
    setProblem(null)
    setSaved(false)

    try {
      const profile = await updateProfile(values)
      updateCustomer(profile)
      form.reset({ name: profile.name ?? '', phone_number: profile.phone_number ?? '' })
      setSaved(true)
    } catch (error) {
      setProblem(applyServerErrors(form, error))
    }
  })

  return (
    <div className="mx-auto max-w-md space-y-4">
      <h1 className="text-2xl font-semibold">Your profile</h1>

      <form onSubmit={submit} className="space-y-4 rounded-lg bg-white p-6 shadow-sm" noValidate>
        {customer?.email && (
          <Field label="Email" hint="Your email is used to sign in and cannot be changed here.">
            <Input value={customer.email} disabled readOnly />
          </Field>
        )}
        <Field label="Name" htmlFor="name" error={form.formState.errors.name?.message}>
          <Input id="name" autoComplete="name" {...form.register('name')} />
        </Field>
        <Field label="Phone number" htmlFor="phone_number" error={form.formState.errors.phone_number?.message}>
          <Input id="phone_number" type="tel" autoComplete="tel" {...form.register('phone_number')} />
        </Field>

        <FormError message={problem} />
        {saved && <p role="status" className="text-sm text-green-700">Profile saved.</p>}

        <Button type="submit" disabled={form.formState.isSubmitting}>
          {form.formState.isSubmitting ? 'Saving…' : 'Save changes'}
        </Button>
      </form>
    </div>
  )
}
