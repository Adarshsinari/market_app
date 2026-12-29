import { zodResolver } from '@hookform/resolvers/zod'
import { Archive, Pencil, Plus, PowerOff, Trash2 } from 'lucide-react'
import { useState } from 'react'
import { useFieldArray, useForm, type UseFormReturn } from 'react-hook-form'
import { Link, useNavigate, useParams } from 'react-router-dom'
import { z } from 'zod'

import { flattenCategories, useCategories } from '@/api/categories'
import {
  useArchiveProduct,
  useCreateProduct,
  useDeactivateVariant,
  useProduct,
  useSaveVariant,
  useUpdateProduct,
  type Product,
  type Variant,
} from '@/api/products'
import { DangerIconButton } from '@/components/DangerIconButton'
import { PageSkeleton } from '@/components/PageSkeleton'
import { ConfirmDialog } from '@/components/ConfirmDialog'
import { Field, FormError } from '@/components/Field'
import { KeyValueRows } from '@/components/KeyValueRows'
import { ProductImages } from '@/components/ProductImages'
import { StatusBadge } from '@/components/ui/badge'
import { Button } from '@/components/ui/button'
import { Dialog } from '@/components/ui/dialog'
import { Input, Select, Textarea } from '@/components/ui/input'
import {
  emptyVariant,
  formToVariantPayload,
  keyValueRows,
  objectToRows,
  rowsToObject,
  variantSchema,
  variantToForm,
  VariantFields,
  type VariantFormValues,
} from '@/components/variantForm'
import { applyServerErrors, errorAt } from '@/lib/forms'
import { formatPrice } from '@/lib/money'

const productSchema = z.object({
  name: z.string().trim().min(1, 'Name is required.').max(300, 'Name is too long.'),
  category_id: z.string().min(1, 'Choose a category.'),
  description: z.string(),
  attributes: keyValueRows,
  status: z.enum(['DRAFT', 'ACTIVE', 'ARCHIVED']),
})

const newProductSchema = productSchema.extend({
  variants: z.array(variantSchema).min(1, 'Add at least one variant.'),
})

type ProductFormValues = z.infer<typeof productSchema>
type NewProductFormValues = z.infer<typeof newProductSchema>

function toPayload(values: ProductFormValues) {
  return {
    name: values.name.trim(),
    category_id: Number(values.category_id),
    description: values.description,
    attributes: rowsToObject(values.attributes),
    status: values.status,
  }
}

type ProductFieldsProps = {
  form: UseFormReturn<ProductFormValues>
  // The product's current category stays selectable even if it is inactive.
  currentCategoryId?: number
}

function ProductFields({ form, currentCategoryId }: ProductFieldsProps) {
  const categories = useCategories()
  const options = flattenCategories(categories.data ?? []).filter(
    ({ node }) => node.status === 'ACTIVE' || node.id === currentCategoryId,
  )
  const { errors } = form.formState

  return (
    <div className="grid gap-5 lg:grid-cols-2">
      <div className="space-y-5">
        <Field label="Name" htmlFor="product-name" error={errors.name?.message}>
          <Input id="product-name" aria-invalid={!!errors.name} {...form.register('name')} />
        </Field>
        <div className="grid gap-4 sm:grid-cols-2">
          <Field label="Category" htmlFor="product-category" error={errors.category_id?.message}>
            <Select id="product-category" aria-invalid={!!errors.category_id} {...form.register('category_id')}>
              <option value="">Choose a category</option>
              {options.map(({ node, depth }) => (
                <option key={node.id} value={node.id}>
                  {'— '.repeat(depth - 1)}
                  {node.name}
                  {node.status === 'INACTIVE' ? ' (inactive)' : ''}
                </option>
              ))}
            </Select>
          </Field>
          <Field
            label="Status"
            htmlFor="product-status"
            error={errors.status?.message}
            hint="An active product needs at least one active variant."
          >
            <Select id="product-status" {...form.register('status')}>
              <option value="DRAFT">Draft</option>
              <option value="ACTIVE">Active</option>
              <option value="ARCHIVED">Archived</option>
            </Select>
          </Field>
        </div>
      </div>
      <Field label="Description" htmlFor="product-description" error={errors.description?.message}>
        <Textarea id="product-description" className="min-h-32" {...form.register('description')} />
      </Field>
      <div className="lg:col-span-2">
        <Field label="Attributes" hint="Facts shared by every variant, such as material.">
          <KeyValueRows form={form} name="attributes" keyPlaceholder="Name (material)" valuePlaceholder="Value (cotton)" addLabel="Add Attribute" />
        </Field>
      </div>
    </div>
  )
}

export function ProductCreatePage() {
  const navigate = useNavigate()
  const create = useCreateProduct()
  const [formError, setFormError] = useState<string | null>(null)

  const form = useForm<NewProductFormValues>({
    resolver: zodResolver(newProductSchema),
    defaultValues: {
      name: '',
      category_id: '',
      description: '',
      attributes: [],
      status: 'DRAFT',
      variants: [emptyVariant],
    },
  })
  const variants = useFieldArray({ control: form.control, name: 'variants' })

  const submit = form.handleSubmit(async (values) => {
    setFormError(null)

    try {
      const product = await create.mutateAsync({
        ...toPayload(values),
        variants: values.variants.map(formToVariantPayload),
      })
      navigate(`/admin/products/${product.id}`, { replace: true })
    } catch (error) {
      setFormError(applyServerErrors(form, error))
    }
  })

  return (
    <form onSubmit={submit} className="mx-auto w-full max-w-[100rem] space-y-5">
      <div className="flex items-center justify-between">
        <h1 className="text-2xl font-semibold">New Product</h1>
        <Link to="/admin/products" className="text-sm underline">
          Back To Products
        </Link>
      </div>

      <section className="rounded-lg bg-white p-6 shadow-sm">
        <ProductFields form={form as unknown as UseFormReturn<ProductFormValues>} />
      </section>

      <p className="rounded-lg bg-white p-4 text-sm text-slate-600 shadow-sm">
        Images can be added after the product is created.
      </p>

      <section className="space-y-4 rounded-lg bg-white p-6 shadow-sm">
        <h2 className="text-lg font-semibold">Variants</h2>
        {errorAt(form, 'variants') && <p className="text-sm text-red-600">{errorAt(form, 'variants')}</p>}
        {variants.fields.map((field, index) => (
          <div key={field.id} className="space-y-3 rounded-md border border-slate-200 p-4">
            <div className="flex items-center justify-between">
              <h3 className="text-sm font-medium">Variant {index + 1}</h3>
              {variants.fields.length > 1 && (
                <DangerIconButton icon={<Trash2 size={14} />} label={`Remove variant ${index + 1}`} onClick={() => variants.remove(index)} />
              )}
            </div>
            <VariantFields form={form} prefix={`variants.${index}.`} />
          </div>
        ))}
        <Button variant="outline" onClick={() => variants.append(emptyVariant)}>
          <Plus size={14} />
          Add Variant
        </Button>
      </section>

      <FormError message={formError} />

      <div className="flex justify-end gap-2">
        <Button variant="outline" onClick={() => navigate('/admin/products')}>
          Cancel
        </Button>
        <Button type="submit" disabled={create.isPending}>
          Create Product
        </Button>
      </div>
    </form>
  )
}

export function ProductEditPage() {
  const id = Number(useParams().id)
  const product = useProduct(id)

  if (product.isPending) return <PageSkeleton />

  if (product.isError) {
    return (
      <div className="mx-auto w-full max-w-[100rem] space-y-5">
        <FormError message={product.error.message} />
        <Link to="/admin/products" className="text-sm underline">
          Back To Products
        </Link>
      </div>
    )
  }

  // Keyed so the form starts again from the saved values after each save.
  return <ProductEditor key={product.data.updated_at} product={product.data} />
}

function ProductEditor({ product }: { product: Product }) {
  const update = useUpdateProduct(product.id)
  const archive = useArchiveProduct(product.id)
  const deactivate = useDeactivateVariant(product.id)
  const [formError, setFormError] = useState<string | null>(null)
  const [saved, setSaved] = useState(false)
  const [archiving, setArchiving] = useState(false)
  const [editingVariant, setEditingVariant] = useState<Variant | 'new' | null>(null)
  const [deactivating, setDeactivating] = useState<Variant | null>(null)

  const form = useForm<ProductFormValues>({
    resolver: zodResolver(productSchema),
    defaultValues: {
      name: product.name,
      category_id: String(product.category_id),
      description: product.description,
      attributes: objectToRows(product.attributes),
      status: product.status,
    },
  })

  const submit = form.handleSubmit(async (values) => {
    setFormError(null)
    setSaved(false)

    try {
      await update.mutateAsync(toPayload(values))
      setSaved(true)
    } catch (error) {
      setFormError(applyServerErrors(form, error))
    }
  })

  return (
    <div className="mx-auto w-full max-w-[100rem] space-y-5">
      <div className="flex items-center justify-between">
        <div className="flex items-center gap-3">
          <h1 className="text-2xl font-semibold">{product.name}</h1>
          <StatusBadge status={product.status} />
        </div>
        <Link to="/admin/products" className="text-sm underline">
          Back To Products
        </Link>
      </div>

      <div className="grid items-start gap-5 xl:grid-cols-[minmax(0,1fr)_28rem]">
        <div className="space-y-5">
          <form onSubmit={submit} className="space-y-4 rounded-lg bg-white p-6 shadow-sm">
            <p className="text-xs text-slate-500">Slug: {product.slug}</p>
            <ProductFields form={form} currentCategoryId={product.category_id} />
            <FormError message={formError} />
            {saved && <p className="text-sm text-green-700">Saved.</p>}
            <div className="sticky bottom-0 -mx-6 -mb-6 flex justify-between rounded-b-lg border-t border-slate-200 bg-white/90 px-6 py-3 backdrop-blur">
              {product.status !== 'ARCHIVED' ? (
                <Button variant="outline" onClick={() => setArchiving(true)}>
                  <Archive size={14} />
                  Archive
                </Button>
              ) : (
                <span />
              )}
              <Button type="submit" disabled={update.isPending}>
                Save Changes
              </Button>
            </div>
          </form>

          <section className="space-y-4 rounded-lg bg-white p-6 shadow-sm">
            <div className="flex items-center justify-between">
              <h2 className="text-lg font-semibold">Variants</h2>
              <Button variant="outline" size="sm" onClick={() => setEditingVariant('new')}>
                <Plus size={14} />
                Add Variant
              </Button>
            </div>

            <table className="w-full text-left text-sm">
              <thead className="border-b border-slate-200 text-slate-500">
                <tr>
                  <th className="py-3 pr-4 font-medium">SKU</th>
                  <th className="py-3 pr-4 font-medium">Options</th>
                  <th className="py-3 pr-4 font-medium">Price</th>
                  <th className="py-3 pr-4 font-medium">Stock</th>
                  <th className="py-3 pr-4 font-medium">Status</th>
                  <th />
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100">
                {product.variants.map((variant) => (
                  <tr key={variant.id} className="transition-colors hover:bg-slate-100">
                    <td className="py-3 pr-4">{variant.sku}</td>
                    <td className="py-3 pr-4">
                      {Object.entries(variant.options).map(([key, value]) => `${key}: ${value}`).join(', ') || '—'}
                    </td>
                    <td className="py-3 pr-4">
                      {formatPrice(variant.price)}
                      {variant.compare_at_price && (
                        <span className="ml-1 text-xs text-slate-400 line-through">{formatPrice(variant.compare_at_price)}</span>
                      )}
                    </td>
                    <td className="py-3 pr-4">{variant.stock_quantity}</td>
                    <td className="py-3 pr-4">
                      <StatusBadge status={variant.status} />
                    </td>
                    <td className="py-3 pr-4 text-right">
                      <Button variant="ghost" size="sm" aria-label={`Edit ${variant.sku}`} onClick={() => setEditingVariant(variant)}>
                        <Pencil size={14} />
                      </Button>
                      {variant.status === 'ACTIVE' && (
                        <DangerIconButton
                          icon={<PowerOff size={14} />}
                          label={`Deactivate ${variant.sku}`}
                          side="left"
                          onClick={() => setDeactivating(variant)}
                        />
                      )}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </section>
        </div>

        <ProductImages product={product} />
      </div>

      {editingVariant && (
        <VariantDialog
          productId={product.id}
          variant={editingVariant === 'new' ? undefined : editingVariant}
          onClose={() => setEditingVariant(null)}
        />
      )}

      <ConfirmDialog
        open={archiving}
        onOpenChange={(open) => {
          setArchiving(open)
          if (!open) archive.reset()
        }}
        title="Archive This Product?"
        description="The product is kept with its variants but marked archived. You can make it active again by changing its status."
        confirmLabel="Archive"
        busy={archive.isPending}
        error={archive.error?.message}
        onConfirm={() => archive.mutate(undefined, { onSuccess: () => setArchiving(false) })}
      />

      <ConfirmDialog
        open={deactivating !== null}
        onOpenChange={(open) => {
          if (!open) {
            setDeactivating(null)
            deactivate.reset()
          }
        }}
        title={`Deactivate ${deactivating?.sku ?? ''}?`}
        description="The variant is kept but can no longer be sold. An active product must keep at least one active variant."
        confirmLabel="Deactivate"
        busy={deactivate.isPending}
        error={deactivate.error?.message}
        onConfirm={() => {
          if (deactivating) deactivate.mutate(deactivating.id, { onSuccess: () => setDeactivating(null) })
        }}
      />
    </div>
  )
}

function VariantDialog({ productId, variant, onClose }: { productId: number; variant?: Variant; onClose: () => void }) {
  const save = useSaveVariant(productId, variant?.id)
  const [formError, setFormError] = useState<string | null>(null)

  const form = useForm<VariantFormValues>({
    resolver: zodResolver(variantSchema),
    defaultValues: variant ? variantToForm(variant) : emptyVariant,
  })

  const submit = form.handleSubmit(async (values) => {
    setFormError(null)

    try {
      await save.mutateAsync(formToVariantPayload(values))
      onClose()
    } catch (error) {
      setFormError(applyServerErrors(form, error))
    }
  })

  return (
    <Dialog open onOpenChange={(open) => !open && onClose()} title={variant ? 'Edit Variant' : 'New Variant'} wide>
      <form onSubmit={submit} className="space-y-3">
        <VariantFields form={form} prefix="" />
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
