import { ArrowLeft, ArrowRight, Trash2, Upload } from 'lucide-react'
import { DangerIconButton } from '@/components/DangerIconButton'
import { useRef, useState, type ChangeEvent } from 'react'

import {
  useDeactivateImage,
  useUpdateImage,
  useUploadImage,
  type Product,
  type ProductImage,
} from '@/api/products'

import { ConfirmDialog } from './ConfirmDialog'
import { FormError } from './Field'
import { Button } from './ui/button'
import { Select } from './ui/input'

const MAX_BYTES = 5 * 1024 * 1024
const TYPES = ['image/jpeg', 'image/png', 'image/webp']

export function ProductImages({ product }: { product: Product }) {
  const upload = useUploadImage(product.id)
  const update = useUpdateImage(product.id)
  const remove = useDeactivateImage(product.id)
  const fileInput = useRef<HTMLInputElement>(null)
  const [uploading, setUploading] = useState(false)
  const [problems, setProblems] = useState<string[]>([])
  const [removing, setRemoving] = useState<ProductImage | null>(null)

  const images = product.images

  const addFiles = async (event: ChangeEvent<HTMLInputElement>) => {
    const files = Array.from(event.target.files ?? [])
    event.target.value = ''
    const failed: string[] = []

    setUploading(true)

    // One at a time, so the server's image limit is applied in order.
    for (const file of files) {
      if (!TYPES.includes(file.type)) {
        failed.push(`${file.name}: must be a JPEG, PNG or WebP file.`)
      } else if (file.size > MAX_BYTES) {
        failed.push(`${file.name}: must be 5 MB or smaller.`)
      } else {
        try {
          await upload.mutateAsync(file)
        } catch (error) {
          failed.push(`${file.name}: ${error instanceof Error ? error.message : 'upload failed.'}`)
        }
      }
    }

    setProblems(failed)
    setUploading(false)
  }

  // Moves an image by renumbering the whole list, so ties in sort_order cannot get in the way.
  const move = async (index: number, step: -1 | 1) => {
    const order = [...images]
    const [moved] = order.splice(index, 1)
    order.splice(index + step, 0, moved)

    setProblems([])

    try {
      for (const [position, image] of order.entries()) {
        if (image.sort_order !== position) await update.mutateAsync({ id: image.id, sort_order: position })
      }
    } catch (error) {
      setProblems([error instanceof Error ? error.message : 'Could not reorder images.'])
    }
  }

  const link = (image: ProductImage, value: string) => {
    setProblems([])
    update.mutate(
      { id: image.id, variant_id: value ? Number(value) : null },
      { onError: (error) => setProblems([error.message]) },
    )
  }

  return (
    <section className="space-y-3 rounded-lg bg-white p-6 shadow-sm">
      <div className="flex items-center justify-between">
        <h2 className="text-lg font-semibold">Images</h2>
        <Button variant="outline" size="sm" disabled={uploading} onClick={() => fileInput.current?.click()}>
          <Upload size={14} />
          {uploading ? 'Uploading…' : 'Upload Images'}
        </Button>
        <input
          ref={fileInput}
          type="file"
          multiple
          accept={TYPES.join(',')}
          className="hidden"
          aria-label="Choose images"
          onChange={(event) => void addFiles(event)}
        />
      </div>
      <p className="text-xs text-slate-500">JPEG, PNG or WebP, up to 5 MB each and 10 per product. The first image is the main one.</p>

      {problems.length > 0 && <FormError message={problems.join(' ')} />}

      {images.length === 0 && <p className="text-sm text-slate-500">No images yet.</p>}

      <ul className="grid grid-cols-2 gap-3 sm:grid-cols-3">
        {images.map((image, index) => (
          <li key={image.id} className="space-y-2 rounded-md border border-slate-200 p-2">
            <img src={image.url} alt={`${product.name}, image ${index + 1}`} className="aspect-square w-full rounded object-cover" />
            <Select
              aria-label={`Variant for image ${index + 1}`}
              value={image.variant_id ?? ''}
              onChange={(event) => link(image, event.target.value)}
            >
              <option value="">Whole product</option>
              {product.variants.map((variant) => (
                <option key={variant.id} value={variant.id}>
                  {variant.sku}
                </option>
              ))}
            </Select>
            <div className="flex justify-between">
              <span>
                <Button variant="ghost" size="sm" aria-label="Move earlier" disabled={index === 0} onClick={() => void move(index, -1)}>
                  <ArrowLeft size={14} />
                </Button>
                <Button
                  variant="ghost"
                  size="sm"
                  aria-label="Move later"
                  disabled={index === images.length - 1}
                  onClick={() => void move(index, 1)}
                >
                  <ArrowRight size={14} />
                </Button>
              </span>
              <DangerIconButton icon={<Trash2 size={14} />} label={`Remove image ${index + 1}`} onClick={() => setRemoving(image)} />
            </div>
          </li>
        ))}
      </ul>

      <ConfirmDialog
        open={removing !== null}
        onOpenChange={(open) => {
          if (!open) {
            setRemoving(null)
            remove.reset()
          }
        }}
        title="Remove This Image?"
        description="It disappears from the product. The file itself is kept."
        confirmLabel="Remove"
        busy={remove.isPending}
        error={remove.error?.message}
        onConfirm={() => {
          if (removing) remove.mutate(removing.id, { onSuccess: () => setRemoving(null) })
        }}
      />
    </section>
  )
}
