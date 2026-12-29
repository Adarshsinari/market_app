import { zodResolver } from '@hookform/resolvers/zod'
import { ArrowDown, ArrowUp, Eye, EyeOff, Pencil, Plus } from 'lucide-react'
import { useState } from 'react'
import { useForm } from 'react-hook-form'
import { z } from 'zod'

import { useBanners, useSaveBanner, useUpdateBanner, type Banner } from '@/api/banners'
import { PageSkeleton } from '@/components/PageSkeleton'
import { Field, FormError } from '@/components/Field'
import { StatusBadge } from '@/components/ui/badge'
import { Button } from '@/components/ui/button'
import { Dialog } from '@/components/ui/dialog'
import { Input } from '@/components/ui/input'
import { ApiError } from '@/lib/api'
import { applyServerErrors } from '@/lib/forms'

const schema = z.object({
  title: z.string().trim().max(120),
  subtitle: z.string().trim().max(300),
  button_label: z.string().trim().max(40),
  link: z.string().trim().max(500),
})

type Values = z.infer<typeof schema>

function BannerForm({ banner, onDone }: { banner?: Banner; onDone: () => void }) {
  const save = useSaveBanner(banner?.id)
  const [file, setFile] = useState<File | null>(null)
  const [problem, setProblem] = useState<string | null>(null)

  const form = useForm<Values>({
    resolver: zodResolver(schema),
    defaultValues: {
      title: banner?.title ?? '',
      subtitle: banner?.subtitle ?? '',
      button_label: banner?.button_label ?? '',
      link: banner?.link ?? '',
    },
  })
  const errors = form.formState.errors

  const submit = form.handleSubmit(async (values) => {
    setProblem(null)

    if (!banner && !file) {
      setProblem('Choose a picture for the banner.')
      return
    }

    try {
      await save.mutateAsync({ fields: values, image: file })
      onDone()
    } catch (error) {
      setProblem(applyServerErrors(form, error))
    }
  })

  return (
    <form onSubmit={submit} className="space-y-3" noValidate>
      <Field label="Title (Optional)" htmlFor="b-title" error={errors.title?.message}>
        <Input id="b-title" {...form.register('title')} />
      </Field>
      <Field label="Text Under The Title (Optional)" htmlFor="b-sub" error={errors.subtitle?.message}>
        <Input id="b-sub" placeholder="Up to 50% off this week" {...form.register('subtitle')} />
      </Field>
      <div className="grid grid-cols-2 gap-3">
        <Field label="Button Text" htmlFor="b-button" error={errors.button_label?.message}>
          <Input id="b-button" placeholder="Shop now" {...form.register('button_label')} />
        </Field>
        <Field
          label="Button Link"
          htmlFor="b-link"
          error={errors.link?.message}
          info="A page such as /c/shoes, or a full https:// address."
        >
          <Input id="b-link" placeholder="/c/shoes" {...form.register('link')} />
        </Field>
      </div>
      <Field
        label={banner ? 'Replace picture (optional)' : 'Picture'}
        htmlFor="b-image"
        info="JPEG, PNG or WebP, up to 5 MB. Wide pictures (about 8:3) look best."
      >
        <input
          id="b-image"
          type="file"
          accept="image/jpeg,image/png,image/webp"
          onChange={(event) => setFile(event.target.files?.[0] ?? null)}
          className="block w-full text-sm"
        />
      </Field>

      <FormError message={problem} />

      <div className="flex justify-end gap-2 pt-2">
        <Button variant="outline" onClick={onDone}>
          Cancel
        </Button>
        <Button type="submit" disabled={form.formState.isSubmitting}>
          {form.formState.isSubmitting ? 'Saving…' : 'Save Banner'}
        </Button>
      </div>
    </form>
  )
}

export function BannersPage() {
  const banners = useBanners()
  const update = useUpdateBanner()
  const [editing, setEditing] = useState<Banner | 'new' | null>(null)
  const [problem, setProblem] = useState<string | null>(null)

  const list = banners.data ?? []

  const change = async (id: number, fields: Parameters<typeof update.mutateAsync>[0]['fields']) => {
    setProblem(null)

    try {
      await update.mutateAsync({ id, fields })
    } catch (error) {
      setProblem(error instanceof ApiError ? error.message : 'Something went wrong. Please try again.')
    }
  }

  // Renumber from the new order, so equal or gappy positions cannot get in the way.
  const move = async (position: number, step: -1 | 1) => {
    const order = [...list]
    const [moved] = order.splice(position, 1)
    order.splice(position + step, 0, moved)

    for (const [index, banner] of order.entries()) {
      if (banner.sort_order !== index) await change(banner.id, { sort_order: index })
    }
  }

  return (
    <div className="mx-auto w-full max-w-[100rem] space-y-5">
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-2xl font-semibold">Slider</h1>
          <p className="text-sm text-slate-500">The slides at the top of your store's home page. Up to 10 can be shown.</p>
        </div>
        <Button onClick={() => setEditing('new')}>
          <Plus size={16} />
          Add Banner
        </Button>
      </div>

      {banners.isError && <FormError message="Could not load the banners." />}
      {banners.isPending && <PageSkeleton />}
      <FormError message={problem} />
      {banners.data && list.length === 0 && (
        <p className="rounded-lg bg-white p-8 text-center text-slate-600">
          No banners yet. Add one to show offers on your home page.
        </p>
      )}

      <ul className="grid gap-4 xl:grid-cols-2">
        {list.map((banner, position) => (
          <li key={banner.id} className="flex items-center gap-4 rounded-lg bg-white p-4 shadow-sm">
            <img src={banner.image} alt="" className="h-16 w-40 shrink-0 rounded object-cover" />
            <div className="min-w-0 flex-1">
              <div className="flex items-center gap-2">
                <p className="truncate font-medium">{banner.title || <span className="text-slate-400">Picture only</span>}</p>
                <StatusBadge status={banner.status} />
              </div>
              {banner.subtitle && <p className="truncate text-sm text-slate-500">{banner.subtitle}</p>}
              {banner.link && <p className="truncate text-xs text-slate-400">{banner.button_label || 'Link'} → {banner.link}</p>}
            </div>
            <div className="flex shrink-0 items-center gap-1">
              <Button variant="ghost" size="sm" aria-label="Move up" disabled={position === 0 || update.isPending} onClick={() => void move(position, -1)}>
                <ArrowUp size={14} />
              </Button>
              <Button variant="ghost" size="sm" aria-label="Move down" disabled={position === list.length - 1 || update.isPending} onClick={() => void move(position, 1)}>
                <ArrowDown size={14} />
              </Button>
              <Button variant="outline" size="sm" onClick={() => setEditing(banner)}>
                <Pencil size={12} /> Edit
              </Button>
              <Button
                variant="outline"
                size="sm"
                disabled={update.isPending}
                onClick={() => void change(banner.id, { status: banner.status === 'ACTIVE' ? 'INACTIVE' : 'ACTIVE' })}
              >
                {banner.status === 'ACTIVE' ? <EyeOff size={12} /> : <Eye size={12} />}
                {banner.status === 'ACTIVE' ? 'Hide' : 'Show'}
              </Button>
            </div>
          </li>
        ))}
      </ul>

      <Dialog open={editing !== null} onOpenChange={(open) => !open && setEditing(null)} title={editing === 'new' ? 'Add Banner' : 'Edit Banner'}>
        {editing !== null && <BannerForm banner={editing === 'new' ? undefined : editing} onDone={() => setEditing(null)} />}
      </Dialog>
    </div>
  )
}
