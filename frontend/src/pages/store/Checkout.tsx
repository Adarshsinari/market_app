import { zodResolver } from '@hookform/resolvers/zod'
import { useState, type FormEvent } from 'react'
import { useForm } from 'react-hook-form'
import { Link, Navigate, useNavigate } from 'react-router-dom'
import { z } from 'zod'

import { useAddresses, useSaveAddress } from '@/api/addresses'
import { usePlaceOrder } from '@/api/orders'
import { AddressFields, AddressSummary, addressSchema, type AddressValues } from '@/components/AddressFields'
import { Field, FormError } from '@/components/Field'
import { Button } from '@/components/ui/button'
import { Textarea } from '@/components/ui/input'
import { ApiError } from '@/lib/api'
import { useCustomer } from '@/lib/customerAuth'
import { describeOptions } from '@/lib/format'
import { formatPrice } from '@/lib/money'

import { lineProblem, useCartLines } from './Cart'

const schema = addressSchema.extend({
  note: z.string().trim().max(1000),
  save: z.boolean(),
})

type FormValues = z.infer<typeof schema>

/** The order API names the address fields shipping_*; the form uses the shorter names. */
function formField(apiField: string) {
  return apiField.replace(/^shipping_address_line/, 'line').replace(/^shipping_/, '')
}

function shippingFields(address: AddressValues) {
  return {
    shipping_name: address.name,
    shipping_phone: address.phone,
    shipping_address_line1: address.line1,
    shipping_address_line2: address.line2,
    shipping_city: address.city,
    shipping_state: address.state,
    shipping_pincode: address.pincode,
  }
}

export function CheckoutPage() {
  const navigate = useNavigate()
  const { customer } = useCustomer()
  const { cart, lines, ready, problems, subtotal } = useCartLines()
  const place = usePlaceOrder()
  const saveAddress = useSaveAddress()
  const addresses = useAddresses()
  const [formError, setFormError] = useState<string | null>(null)
  // A saved address's id, or 'new' to type one in. Until the shopper picks, the default is used.
  const [picked, setPicked] = useState<number | 'new' | null>(null)

  const saved = addresses.data ?? []
  const choice = picked ?? (saved.find((address) => address.is_default) ?? saved[0])?.id ?? 'new'
  const chosen = typeof choice === 'number' ? saved.find((address) => address.id === choice) : undefined

  const form = useForm<FormValues>({
    resolver: zodResolver(schema),
    defaultValues: {
      name: customer?.name ?? '',
      phone: customer?.phone_number ?? '',
      line1: '',
      line2: '',
      city: '',
      state: '',
      pincode: '',
      note: '',
      save: true,
    },
  })

  // Nothing to order, unless the order was just placed and the cart was emptied.
  if (cart.lines.length === 0 && !place.isSuccess) return <Navigate to="/cart" replace />

  const placeOrder = async (address: AddressValues, note: string, remember: boolean) => {
    setFormError(null)

    try {
      const order = await place.mutateAsync({ items: cart.lines, note, ...shippingFields(address) })
      cart.clear()

      // Saving the address is a courtesy: the order is already placed either way.
      if (remember) await saveAddress.mutateAsync(address).catch(() => undefined)

      navigate(`/orders/${order.number}`, { replace: true, state: { placed: true } })
    } catch (error) {
      if (!(error instanceof ApiError)) {
        setFormError('Something went wrong. Please try again.')
      } else if (Object.keys(error.fieldErrors).some((path) => path.startsWith('items'))) {
        setFormError('Something in your cart changed. Please review your cart and try again.')
      } else {
        for (const [path, message] of Object.entries(error.fieldErrors)) {
          form.setError(formField(path) as keyof FormValues, { type: 'server', message })
        }
        setFormError(error.message)
      }
    }
  }

  const submit = (event: FormEvent) => {
    event.preventDefault()

    if (chosen) {
      void placeOrder(chosen, form.getValues('note').trim(), false)
    } else {
      void form.handleSubmit(({ note, save, ...address }) => placeOrder(address, note, save))()
    }
  }

  const { errors } = form.formState

  return (
    <div className="mx-auto grid max-w-4xl gap-6 md:grid-cols-[1fr_20rem]">
      <form onSubmit={submit} className="space-y-4 rounded-lg bg-white p-6 shadow-sm" noValidate>
        <h1 className="text-2xl font-semibold">Delivery details</h1>

        {saved.length > 0 && (
          <fieldset className="space-y-2">
            <legend className="sr-only">Delivery address</legend>
            {saved.map((address) => (
              <label key={address.id} className="flex cursor-pointer gap-3 rounded-md border border-slate-200 p-3 has-checked:border-slate-900">
                <input type="radio" name="address" checked={choice === address.id} onChange={() => setPicked(address.id)} />
                <AddressSummary address={address} />
              </label>
            ))}
            <label className="flex cursor-pointer gap-3 rounded-md border border-slate-200 p-3 has-checked:border-slate-900">
              <input type="radio" name="address" checked={choice === 'new'} onChange={() => setPicked('new')} />
              <span className="text-sm">Deliver to a different address</span>
            </label>
            <Link to="/account/addresses" className="text-sm underline">
              Manage saved addresses
            </Link>
          </fieldset>
        )}

        {!chosen && (
          <>
            <AddressFields form={form} prefix="checkout" />
            <label className="flex items-center gap-2 text-sm">
              <input type="checkbox" {...form.register('save')} />
              Save this address for next time
            </label>
          </>
        )}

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
