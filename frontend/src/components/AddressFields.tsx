import type { UseFormReturn } from 'react-hook-form'
import { z } from 'zod'

import { Field } from './Field'
import { Input } from './ui/input'

export const addressSchema = z.object({
  name: z.string().trim().min(1, 'Enter a name.').max(300),
  phone: z.string().trim().regex(/^\+?\d{7,15}$/, 'Enter a phone number with 7 to 15 digits.'),
  line1: z.string().trim().min(1, 'Enter the address.').max(255),
  line2: z.string().trim().max(255),
  city: z.string().trim().min(1, 'Enter the city.').max(100),
  state: z.string().trim().min(1, 'Enter the state.').max(100),
  pincode: z.string().trim().regex(/^\d{6}$/, 'Enter a 6-digit pincode.'),
})

export type AddressValues = z.infer<typeof addressSchema>

export const emptyAddress: AddressValues = { name: '', phone: '', line1: '', line2: '', city: '', state: '', pincode: '' }

/** The delivery address inputs, shared by the checkout and the address book. */
export function AddressFields({ form, prefix = 'address' }: { form: UseFormReturn<any>; prefix?: string }) { // oxlint-disable-line no-explicit-any
  const id = (field: string) => `${prefix}-${field}`
  const error = (field: string) => form.formState.errors[field]?.message as string | undefined

  return (
    <div className="space-y-3">
      <Field label="Full name" htmlFor={id('name')} error={error('name')}>
        <Input id={id('name')} autoComplete="name" aria-invalid={!!error('name')} {...form.register('name')} />
      </Field>
      <Field label="Phone number" htmlFor={id('phone')} error={error('phone')}>
        <Input id={id('phone')} autoComplete="tel" inputMode="tel" aria-invalid={!!error('phone')} {...form.register('phone')} />
      </Field>
      <Field label="Address" htmlFor={id('line1')} error={error('line1')}>
        <Input id={id('line1')} autoComplete="address-line1" aria-invalid={!!error('line1')} {...form.register('line1')} />
      </Field>
      <Field label="Apartment, landmark (optional)" htmlFor={id('line2')} error={error('line2')}>
        <Input id={id('line2')} autoComplete="address-line2" {...form.register('line2')} />
      </Field>
      <div className="grid grid-cols-2 gap-3">
        <Field label="City" htmlFor={id('city')} error={error('city')}>
          <Input id={id('city')} autoComplete="address-level2" aria-invalid={!!error('city')} {...form.register('city')} />
        </Field>
        <Field label="State" htmlFor={id('state')} error={error('state')}>
          <Input id={id('state')} autoComplete="address-level1" aria-invalid={!!error('state')} {...form.register('state')} />
        </Field>
      </div>
      <Field label="Pincode" htmlFor={id('pincode')} error={error('pincode')}>
        <Input
          id={id('pincode')}
          autoComplete="postal-code"
          inputMode="numeric"
          maxLength={6}
          aria-invalid={!!error('pincode')}
          {...form.register('pincode')}
        />
      </Field>
    </div>
  )
}

export function AddressSummary({ address }: { address: AddressValues }) {
  return (
    <div className="text-sm">
      <p className="font-medium">{address.name}</p>
      <p>{address.line1}</p>
      {address.line2 && <p>{address.line2}</p>}
      <p>
        {address.city}, {address.state} {address.pincode}
      </p>
      <p className="text-slate-500">{address.phone}</p>
    </div>
  )
}
