import { zodResolver } from '@hookform/resolvers/zod'
import { useState } from 'react'
import { useForm } from 'react-hook-form'
import { Link, Navigate, useNavigate } from 'react-router-dom'
import { z } from 'zod'

import { usePlaceOrder } from '@/api/orders'
import { Field, FormError } from '@/components/Field'
import { Button } from '@/components/ui/button'
import { Input, Textarea } from '@/components/ui/input'
import { ApiError } from '@/lib/api'
import { useCustomer } from '@/lib/customerAuth'
import { describeOptions } from '@/lib/format'
import { applyServerErrors } from '@/lib/forms'
import { formatPrice } from '@/lib/money'

import { lineProblem, useCartLines } from './Cart'

const schema = z.object({
  shipping_name: z.string().trim().min(1, 'Enter your name.').max(300),
  shipping_phone: z.string().trim().regex(/^\+?\d{7,15}$/, 'Enter a phone number with 7 to 15 digits.'),
  shipping_address_line1: z.string().trim().min(1, 'Enter your address.').max(255),
  shipping_address_line2: z.string().trim().max(255),
  shipping_city: z.string().trim().min(1, 'Enter your city.').max(100),
  shipping_state: z.string().trim().min(1, 'Enter your state.').max(100),
  shipping_pincode: z.string().trim().regex(/^\d{6}$/, 'Enter a 6-digit pincode.'),
  note: z.string().trim().max(1000),
})

type FormValues = z.infer<typeof schema>

export function CheckoutPage() {
  const navigate = useNavigate()
  const { customer } = useCustomer()
  const { cart, lines, ready, problems, subtotal } = useCartLines()
  const place = usePlaceOrder()
  const [formError, setFormError] = useState<string | null>(null)

  const form = useForm<FormValues>({
    resolver: zodResolver(schema),
    defaultValues: {
      shipping_name: customer?.name ?? '',
      shipping_phone: customer?.phone_number ?? '',
      shipping_address_line1: '',
      shipping_address_line2: '',
      shipping_city: '',
      shipping_state: '',
      shipping_pincode: '',
      note: '',
    },
  })

  // Nothing to order, unless the order was just placed and the cart was emptied.
  if (cart.lines.length === 0 && !place.isSuccess) return <Navigate to="/cart" replace />

  const submit = form.handleSubmit(async ({ note, ...address }) => {
    setFormError(null)

    try {
      const order = await place.mutateAsync({ items: cart.lines, note, ...address })
      cart.clear()
      navigate(`/orders/${order.number}`, { replace: true, state: { placed: true } })
    } catch (error) {
      if (error instanceof ApiError && Object.keys(error.fieldErrors).some((path) => path.startsWith('items'))) {
        setFormError('Something in your cart changed. Please review your cart and try again.')
      } else {
        setFormError(applyServerErrors(form, error))
      }
    }
  })

  const { errors } = form.formState

  return (
    <div className="mx-auto grid max-w-4xl gap-6 md:grid-cols-[1fr_20rem]">
      <form onSubmit={submit} className="space-y-4 rounded-lg bg-white p-6 shadow-sm" noValidate>
        <h1 className="text-2xl font-semibold">Delivery details</h1>

        <Field label="Full name" htmlFor="shipping_name" error={errors.shipping_name?.message}>
          <Input id="shipping_name" autoComplete="name" {...form.register('shipping_name')} />
        </Field>
        <Field label="Phone number" htmlFor="shipping_phone" error={errors.shipping_phone?.message}>
          <Input id="shipping_phone" autoComplete="tel" inputMode="tel" {...form.register('shipping_phone')} />
        </Field>
        <Field label="Address" htmlFor="shipping_address_line1" error={errors.shipping_address_line1?.message}>
          <Input id="shipping_address_line1" autoComplete="address-line1" {...form.register('shipping_address_line1')} />
        </Field>
        <Field label="Apartment, landmark (optional)" htmlFor="shipping_address_line2" error={errors.shipping_address_line2?.message}>
          <Input id="shipping_address_line2" autoComplete="address-line2" {...form.register('shipping_address_line2')} />
        </Field>
        <div className="grid grid-cols-2 gap-3">
          <Field label="City" htmlFor="shipping_city" error={errors.shipping_city?.message}>
            <Input id="shipping_city" autoComplete="address-level2" {...form.register('shipping_city')} />
          </Field>
          <Field label="State" htmlFor="shipping_state" error={errors.shipping_state?.message}>
            <Input id="shipping_state" autoComplete="address-level1" {...form.register('shipping_state')} />
          </Field>
        </div>
        <Field label="Pincode" htmlFor="shipping_pincode" error={errors.shipping_pincode?.message}>
          <Input id="shipping_pincode" autoComplete="postal-code" inputMode="numeric" maxLength={6} {...form.register('shipping_pincode')} />
        </Field>
        <Field label="Note for the store (optional)" htmlFor="note" error={errors.note?.message}>
          <Textarea id="note" {...form.register('note')} />
        </Field>

        <FormError message={formError} />
        {formError?.includes('cart') && (
          <Link to="/cart" className="text-sm underline">
            Review your cart
          </Link>
        )}

        <Button type="submit" disabled={place.isPending || problems || !ready}>
          {place.isPending ? 'Placing order…' : 'Place order (cash on delivery)'}
        </Button>
      </form>

      <aside className="h-fit space-y-3 rounded-lg bg-white p-6 shadow-sm">
        <h2 className="font-semibold">Order summary</h2>
        <ul className="space-y-2 text-sm">
          {lines.map(({ line, item }) => (
            <li key={line.variant_id} className="flex justify-between gap-2">
              <span>
                {item?.available ? item.product_name : 'Item'} × {line.quantity}
                {item?.available && <span className="block text-xs text-slate-500">{describeOptions(item.options)}</span>}
                {lineProblem(item, line.quantity) && <span className="block text-xs text-red-600">{lineProblem(item, line.quantity)}</span>}
              </span>
              {item?.available && <span>{formatPrice(Number(item.price) * line.quantity)}</span>}
            </li>
          ))}
        </ul>
        <p className="flex justify-between border-t border-slate-200 pt-3 font-semibold">
          <span>Total</span>
          <span>{formatPrice(subtotal)}</span>
        </p>
        <p className="text-xs text-slate-500">Pay in cash when your order arrives. No delivery fee.</p>
      </aside>
    </div>
  )
}
