import type { FieldValues, UseFormReturn } from 'react-hook-form'
import { z } from 'zod'

import type { Variant, VariantPayload } from '@/api/products'
import { errorAt } from '@/lib/forms'

import { Field } from './Field'
import { KeyValueRows } from './KeyValueRows'
import { Input, Select } from './ui/input'

export const keyValueRows = z
  .array(z.object({ key: z.string(), value: z.string() }))
  .superRefine((rows, context) => {
    const seen = new Set<string>()

    rows.forEach((row, index) => {
      const key = row.key.trim()

      if (!key && !row.value.trim()) return

      if (!key) {
        context.addIssue({ code: 'custom', message: 'Enter a name.', path: [index, 'key'] })
      } else if (seen.has(key)) {
        context.addIssue({ code: 'custom', message: 'Names must be different.', path: [index, 'key'] })
      }

      seen.add(key)
    })
  })

const money = z.string().regex(/^\d{1,10}(\.\d{1,2})?$/, 'Enter an amount such as 10 or 10.50.')

export const variantSchema = z.object({
  sku: z.string().trim().min(1, 'SKU is required.').max(100, 'SKU is too long.'),
  options: keyValueRows,
  price: money,
  compare_at_price: z.union([z.literal(''), money]),
  stock_quantity: z.string().regex(/^\d{1,9}$/, 'Enter a whole number, 0 or more.'),
  status: z.enum(['ACTIVE', 'INACTIVE']),
})

export type VariantFormValues = z.infer<typeof variantSchema>

export const emptyVariant: VariantFormValues = {
  sku: '',
  options: [],
  price: '',
  compare_at_price: '',
  stock_quantity: '0',
  status: 'ACTIVE',
}

export function rowsToObject(rows: { key: string; value: string }[]) {
  return Object.fromEntries(
    rows.filter((row) => row.key.trim()).map((row) => [row.key.trim(), row.value.trim()]),
  )
}

export function objectToRows(values: Record<string, unknown>) {
  return Object.entries(values).map(([key, value]) => ({
    key,
    value: typeof value === 'object' ? JSON.stringify(value) : String(value ?? ''),
  }))
}

export function variantToForm(variant: Variant): VariantFormValues {
  return {
    sku: variant.sku,
    options: objectToRows(variant.options),
    price: variant.price,
    compare_at_price: variant.compare_at_price ?? '',
    stock_quantity: String(variant.stock_quantity),
    status: variant.status,
  }
}

export function formToVariantPayload(values: VariantFormValues): VariantPayload {
  return {
    sku: values.sku.trim(),
    options: rowsToObject(values.options),
    price: values.price,
    compare_at_price: values.compare_at_price || null,
    stock_quantity: Number(values.stock_quantity),
    status: values.status,
  }
}

type VariantFieldsProps = {
  // oxlint-disable-next-line no-explicit-any
  form: UseFormReturn<any>
  // Where the variant sits in the form: "" for a lone variant, "variants.0." in a list.
  prefix: string
}

export function VariantFields({ form, prefix }: VariantFieldsProps) {
  const error = (field: string) => errorAt(form as UseFormReturn<FieldValues>, `${prefix}${field}`)
  const id = (field: string) => `${prefix}${field}`.replaceAll('.', '-')

  return (
    <div className="space-y-3">
      <div className="grid grid-cols-2 gap-3">
        <Field label="SKU" htmlFor={id('sku')} error={error('sku')}>
          <Input id={id('sku')} aria-invalid={!!error('sku')} {...form.register(`${prefix}sku`)} />
        </Field>
        <Field label="Status" htmlFor={id('status')} error={error('status')}>
          <Select id={id('status')} {...form.register(`${prefix}status`)}>
            <option value="ACTIVE">Active</option>
            <option value="INACTIVE">Inactive</option>
          </Select>
        </Field>
        <Field label="Price (₹)" htmlFor={id('price')} error={error('price')}>
          <Input id={id('price')} inputMode="decimal" aria-invalid={!!error('price')} {...form.register(`${prefix}price`)} />
        </Field>
        <Field label="Compare-At Price (₹)" htmlFor={id('compare')} error={error('compare_at_price')} hint="Optional">
          <Input
            id={id('compare')}
            inputMode="decimal"
            aria-invalid={!!error('compare_at_price')}
            {...form.register(`${prefix}compare_at_price`)}
          />
        </Field>
        <Field label="Stock" htmlFor={id('stock')} error={error('stock_quantity')}>
          <Input
            id={id('stock')}
            inputMode="numeric"
            aria-invalid={!!error('stock_quantity')}
            {...form.register(`${prefix}stock_quantity`)}
          />
        </Field>
      </div>

      <Field
        label="Options"
        hint="For example size = M. Leave empty if the product has no options."
      >
        <KeyValueRows
          form={form}
          name={`${prefix}options`}
          keyPlaceholder="Name (size)"
          valuePlaceholder="Value (M)"
          addLabel="Add option"
        />
      </Field>
    </div>
  )
}
