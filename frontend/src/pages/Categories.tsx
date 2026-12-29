import { zodResolver } from '@hookform/resolvers/zod'
import { Pencil, Plus, PowerOff, Trash2 } from 'lucide-react'
import { useState } from 'react'
import { useForm } from 'react-hook-form'
import { z } from 'zod'

import {
  flattenCategories,
  MAX_CATEGORY_DEPTH,
  useCategories,
  useCategoryImage,
  useDeactivateCategory,
  useSaveCategory,
  type CategoryNode,
} from '@/api/categories'
import { DangerIconButton } from '@/components/DangerIconButton'
import { PageSkeleton } from '@/components/PageSkeleton'
import { ConfirmDialog } from '@/components/ConfirmDialog'
import { Field, FormError } from '@/components/Field'
import { Button } from '@/components/ui/button'
import { StatusBadge } from '@/components/ui/badge'
import { Dialog } from '@/components/ui/dialog'
import { Input, Select } from '@/components/ui/input'
import { ApiError } from '@/lib/api'
import { applyServerErrors } from '@/lib/forms'

const schema = z.object({
  name: z.string().trim().min(1, 'Name is required.').max(300, 'Name is too long.'),
  parent_id: z.string(),
  sort_order: z.string().regex(/^\d{1,9}$/, 'Enter a whole number, 0 or more.'),
  status: z.enum(['ACTIVE', 'INACTIVE']),
})

type FormValues = z.infer<typeof schema>

function height(node: CategoryNode): number {
  return 1 + Math.max(0, ...node.children.map(height))
}

function inSubtree(node: CategoryNode, id: number): boolean {
  return node.id === id || node.children.some((child) => inSubtree(child, id))
}

// target: the category being edited; parentId: preselected parent for a new one.
type DialogTarget = { category?: CategoryNode; parentId?: number }

// One grid for the header and every row, so the columns line up.
const ROW = 'grid items-center gap-x-4 px-5 md:grid-cols-[minmax(0,2fr)_minmax(0,1.5fr)_7rem_15rem]'

export function CategoriesPage() {
  const categories = useCategories()
  const [editing, setEditing] = useState<DialogTarget | null>(null)
  const [deactivating, setDeactivating] = useState<CategoryNode | null>(null)
  const deactivate = useDeactivateCategory()

  const flat = flattenCategories(categories.data ?? [])

  return (
    <div className="mx-auto w-full max-w-[100rem] space-y-5">
      <div className="flex items-center justify-between">
        <h1 className="text-2xl font-semibold">Categories</h1>
        <Button onClick={() => setEditing({})}>
          <Plus size={16} />
          New Category
        </Button>
      </div>

      {categories.isPending && <PageSkeleton />}
      {categories.isError && <FormError message="Could not load categories." />}
      {categories.data && flat.length === 0 && (
        <p className="rounded-lg bg-white p-6 text-sm text-slate-600">No categories yet. Create one to start adding products.</p>
      )}

      {flat.length > 0 && (
        <div className="overflow-hidden rounded-lg bg-white shadow-sm">
          <div className={`${ROW} border-b border-slate-200 py-3 text-sm text-slate-500`}>
            <span className="font-medium">Name</span>
            <span className="hidden font-medium md:block">Slug</span>
            <span className="hidden font-medium md:block">Status</span>
            <span />
          </div>
          <ul className="divide-y divide-slate-100">
            {flat.map(({ node, depth }) => (
              <li key={node.id} className={`${ROW} py-3 transition-colors hover:bg-slate-100`}>
                <span className={node.status === 'INACTIVE' ? 'text-slate-400' : ''} style={{ paddingLeft: (depth - 1) * 32 }}>
                  {node.name}
                </span>
                <span className="hidden truncate text-sm text-slate-500 md:block">{node.slug}</span>
                <span className="hidden md:block">
                  <StatusBadge status={node.status} />
                </span>
                <span className="flex items-center justify-end gap-1">
                  {depth < MAX_CATEGORY_DEPTH && (
                    <Button variant="ghost" size="sm" onClick={() => setEditing({ parentId: node.id })}>
                      <Plus size={14} />
                      Subcategory
                    </Button>
                  )}
                  <Button variant="ghost" size="sm" aria-label={`Edit ${node.name}`} onClick={() => setEditing({ category: node })}>
                    <Pencil size={14} />
                  </Button>
                  {node.status === 'ACTIVE' && (
                    <DangerIconButton
                      icon={<PowerOff size={14} />}
                      label={`Deactivate ${node.name}`}
                      side="left"
                      onClick={() => setDeactivating(node)}
                    />
                  )}
                </span>
              </li>
            ))}
          </ul>
        </div>
      )}

      {editing && (
        <CategoryDialog target={editing} tree={categories.data ?? []} onClose={() => setEditing(null)} />
      )}

      <ConfirmDialog
        open={deactivating !== null}
        onOpenChange={(open) => {
          if (!open) {
            setDeactivating(null)
            deactivate.reset()
          }
        }}
        title={`Deactivate ${deactivating?.name ?? ''}?`}
        description="Its subcategories are deactivated too. Products stay attached and nothing is deleted. You can activate it again by editing it."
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

function CategoryDialog({ target, tree, onClose }: { target: DialogTarget; tree: CategoryNode[]; onClose: () => void }) {
  const { category } = target
  const save = useSaveCategory(category?.id)
  const [formError, setFormError] = useState<string | null>(null)

  const form = useForm<FormValues>({
    resolver: zodResolver(schema),
    defaultValues: {
      name: category?.name ?? '',
      parent_id: String(category ? (category.parent_id ?? '') : (target.parentId ?? '')),
      sort_order: String(category?.sort_order ?? 0),
      status: category?.status ?? 'ACTIVE',
    },
  })

  // A category cannot go under itself or its own subcategories, and the whole
  // subtree has to fit in the allowed number of levels.
  const ownHeight = category ? height(category) : 1
  const parents = flattenCategories(tree).filter(
    ({ node, depth }) => !(category && inSubtree(category, node.id)) && depth + ownHeight <= MAX_CATEGORY_DEPTH,
  )

  const submit = form.handleSubmit(async (values) => {
    setFormError(null)

    try {
      await save.mutateAsync({
        name: values.name.trim(),
        parent_id: values.parent_id ? Number(values.parent_id) : null,
        sort_order: Number(values.sort_order),
        status: values.status,
      })
      onClose()
    } catch (error) {
      setFormError(applyServerErrors(form, error))
    }
  })

  const { errors } = form.formState

  return (
    <Dialog open onOpenChange={(open) => !open && onClose()} title={category ? 'Edit Category' : 'New Category'}>
      <form onSubmit={submit} className="space-y-3">
        <Field label="Name" htmlFor="category-name" error={errors.name?.message}>
          <Input id="category-name" autoFocus aria-invalid={!!errors.name} {...form.register('name')} />
        </Field>
        <Field label="Parent" htmlFor="category-parent" error={errors.parent_id?.message}>
          <Select id="category-parent" {...form.register('parent_id')}>
            <option value="">None (top level)</option>
            {parents.map(({ node, depth }) => (
              <option key={node.id} value={node.id}>
                {'— '.repeat(depth - 1)}
                {node.name}
              </option>
            ))}
          </Select>
        </Field>
        <div className="grid grid-cols-2 gap-3">
          <Field label="Sort Order" htmlFor="category-sort" error={errors.sort_order?.message}>
            <Input id="category-sort" inputMode="numeric" {...form.register('sort_order')} />
          </Field>
          <Field label="Status" htmlFor="category-status" error={errors.status?.message}>
            <Select id="category-status" {...form.register('status')}>
              <option value="ACTIVE">Active</option>
              <option value="INACTIVE">Inactive</option>
            </Select>
          </Field>
        </div>
        {category ? (
          <CategoryPicture category={category} />
        ) : (
          <p className="text-xs text-slate-500">You can add a picture after the category is saved.</p>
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

/** The picture shown on the storefront's category tile. Saves as soon as a file is chosen. */
function CategoryPicture({ category }: { category: CategoryNode }) {
  const picture = useCategoryImage(category.id)
  // The list refreshes after a change; until then show what was just uploaded or removed.
  const [shown, setShown] = useState<string | null>(category.image)
  const [problem, setProblem] = useState<string | null>(null)

  const change = async (file: File | null) => {
    setProblem(null)

    try {
      await picture.mutateAsync(file)
      setShown(file ? URL.createObjectURL(file) : null)
    } catch (error) {
      setProblem(error instanceof ApiError ? (error.fieldErrors.image ?? error.message) : 'Could not save the picture.')
    }
  }

  return (
    <div className="space-y-2">
      <p className="text-sm font-medium">Picture</p>
      <div className="flex items-center gap-3">
        <div className="h-16 w-24 shrink-0 overflow-hidden rounded bg-slate-100">
          {shown && <img src={shown} alt="" className="size-full object-cover" />}
        </div>
        <div className="space-y-1 text-sm">
          <input
            type="file"
            accept="image/jpeg,image/png,image/webp"
            aria-label="Category picture"
            disabled={picture.isPending}
            onChange={(event) => {
              const file = event.target.files?.[0]
              if (file) void change(file)
            }}
          />
          {shown && (
            <DangerIconButton icon={<Trash2 size={14} />} label="Remove picture" disabled={picture.isPending} onClick={() => void change(null)} />
          )}
        </div>
      </div>
      <p className="text-xs text-slate-500">JPEG, PNG or WebP, up to 5 MB. Shown on the home page tile.</p>
      <FormError message={problem} />
    </div>
  )
}
