import { useState } from 'react'

import type { BestsellerPick, Placement } from '@/api/bestsellers'
import { useCustomSettings, useSaveCustom, type CustomSettings } from '@/api/homeSections'
import { FormError } from '@/components/Field'
import { PageSkeleton } from '@/components/PageSkeleton'
import { ProductPicks } from '@/components/ProductPicks'
import { SectionBasics } from '@/components/SectionBasics'
import { Button } from '@/components/ui/button'
import { ApiError } from '@/lib/api'

function Editor({ settings }: { settings: CustomSettings }) {
  const save = useSaveCustom()
  const [enabled, setEnabled] = useState(settings.enabled)
  const [placement, setPlacement] = useState<Placement>(settings.placement)
  const [title, setTitle] = useState(settings.title)
  const [picks, setPicks] = useState<BestsellerPick[]>(settings.picks)
  const [message, setMessage] = useState<{ ok: boolean; text: string } | null>(null)

  const submit = async () => {
    setMessage(null)

    try {
      await save.mutateAsync({ enabled, placement, title, product_ids: picks.map((pick) => pick.id) })
      setMessage({ ok: true, text: 'Saved. Your store now shows this section.' })
    } catch (error) {
      setMessage({ ok: false, text: error instanceof ApiError ? (error.fieldErrors.product_ids ?? error.fieldErrors.title ?? error.message) : 'Could not save.' })
    }
  }

  return (
    <div className="space-y-5">
      <div className="grid items-start gap-5 lg:grid-cols-[22rem_minmax(0,1fr)]">
        <SectionBasics
          enabled={enabled}
          placement={placement}
          title={title}
          defaultTitle={settings.default_title}
          onChange={(changes) => {
            if (changes.enabled !== undefined) setEnabled(changes.enabled)
            if (changes.placement !== undefined) setPlacement(changes.placement)
            if (changes.title !== undefined) setTitle(changes.title)
          }}
        />

        <ProductPicks
          picks={picks}
          onChange={setPicks}
          limit={settings.limit}
          intro="Shown in this order. Only the products you pick appear here; nothing is added automatically."
          empty="Nothing picked yet. The section stays hidden until you pick a product."
        />
      </div>

      {message && (message.ok ? <p role="status" className="text-sm text-green-700">{message.text}</p> : <FormError message={message.text} />)}

      <div className="sticky bottom-0 -mx-4 border-t border-slate-200 bg-slate-50/90 px-4 py-3 backdrop-blur md:-mx-6 md:px-6">
        <Button onClick={() => void submit()} disabled={save.isPending}>
          {save.isPending ? 'Saving…' : 'Save'}
        </Button>
      </div>
    </div>
  )
}

export function HomeSectionCustomPage() {
  const settings = useCustomSettings()

  return (
    <div className="mx-auto w-full max-w-[100rem] space-y-5">
      <h1 className="text-2xl font-semibold">Spotlight</h1>

      {settings.isError && <FormError message="Could not load the settings." />}
      {settings.isPending && <PageSkeleton />}
      {settings.data && <Editor key={settings.dataUpdatedAt} settings={settings.data} />}
    </div>
  )
}
