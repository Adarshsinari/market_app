import { useState } from 'react'

import { useBestsellerSettings, useSaveBestsellers, type BestsellerPick, type BestsellerSettings, type Placement } from '@/api/bestsellers'
import { FormError } from '@/components/Field'
import { PageSkeleton } from '@/components/PageSkeleton'
import { ProductPicks } from '@/components/ProductPicks'
import { SectionBasics } from '@/components/SectionBasics'
import { Button } from '@/components/ui/button'
import { ApiError } from '@/lib/api'

function Editor({ settings }: { settings: BestsellerSettings }) {
  const save = useSaveBestsellers()
  const [enabled, setEnabled] = useState(settings.enabled)
  const [placement, setPlacement] = useState<Placement>(settings.placement)
  const [title, setTitle] = useState(settings.title)
  const [picks, setPicks] = useState<BestsellerPick[]>(settings.picks)
  const [message, setMessage] = useState<{ ok: boolean; text: string } | null>(null)

  const submit = async () => {
    setMessage(null)

    try {
      await save.mutateAsync({ enabled, placement, title, product_ids: picks.map((pick) => pick.id) })
      setMessage({ ok: true, text: 'Saved. Your store now shows these bestsellers.' })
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
          intro="Picked products come first, in this order. Fewer than 4 picks are topped up to 4 with the products that sold the most; 4 or more are all shown."
          empty="Nothing picked: the top sellers are shown."
        />
      </div>

      {message && (message.ok ? <p role="status" className="text-sm text-green-700">{message.text}</p> : <FormError message={message.text} />)}

      {/* Stays at the bottom of the screen while the list of picks scrolls. */}
      <div className="sticky bottom-0 -mx-4 border-t border-slate-200 bg-slate-50/90 px-4 py-3 backdrop-blur md:-mx-6 md:px-6">
        <Button onClick={() => void submit()} disabled={save.isPending}>
          {save.isPending ? 'Saving…' : 'Save'}
        </Button>
      </div>
    </div>
  )
}

export function BestsellersPage() {
  const settings = useBestsellerSettings()

  return (
    <div className="mx-auto w-full max-w-[100rem] space-y-5">
      <h1 className="text-2xl font-semibold">Best sellers</h1>

      {settings.isError && <FormError message="Could not load the settings." />}
      {settings.isPending && <PageSkeleton />}
      {settings.data && <Editor key={settings.dataUpdatedAt} settings={settings.data} />}
    </div>
  )
}
