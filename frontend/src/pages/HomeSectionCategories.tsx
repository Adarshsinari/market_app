import { useState } from 'react'

import type { Placement } from '@/api/bestsellers'
import { useCategoriesSettings, useSaveCategoriesRow, type CategoriesSettings, type CategoryPick } from '@/api/homeSections'
import { CategoryPicks } from '@/components/CategoryPicks'
import { FormError } from '@/components/Field'
import { PageSkeleton } from '@/components/PageSkeleton'
import { SectionBasics } from '@/components/SectionBasics'
import { Button } from '@/components/ui/button'
import { ApiError } from '@/lib/api'

function Editor({ settings }: { settings: CategoriesSettings }) {
  const save = useSaveCategoriesRow()
  const [enabled, setEnabled] = useState(settings.enabled)
  const [placement, setPlacement] = useState<Placement>(settings.placement)
  const [title, setTitle] = useState(settings.title)
  const [picks, setPicks] = useState<CategoryPick[]>(settings.picks)
  const [message, setMessage] = useState<{ ok: boolean; text: string } | null>(null)

  const submit = async () => {
    setMessage(null)

    try {
      await save.mutateAsync({ enabled, placement, title, category_ids: picks.map((pick) => pick.id) })
      setMessage({ ok: true, text: 'Saved. Your store now shows these changes.' })
    } catch (error) {
      setMessage({ ok: false, text: error instanceof ApiError ? error.message : 'Could not save.' })
    }
  }

  return (
    <div className="space-y-5">
      <div className="grid items-start gap-5 lg:grid-cols-2">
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

        <CategoryPicks picks={picks} onChange={setPicks} limit={settings.limit} />
      </div>

      {message && (message.ok ? <p role="status" className="text-sm text-green-700">{message.text}</p> : <FormError message={message.text} />)}

      <Button onClick={() => void submit()} disabled={save.isPending}>
        {save.isPending ? 'Saving…' : 'Save'}
      </Button>
    </div>
  )
}

export function HomeSectionCategoriesPage() {
  const settings = useCategoriesSettings()

  return (
    <div className="mx-auto w-full max-w-[100rem] space-y-5">
      <h1 className="text-2xl font-semibold">Categories</h1>

      {settings.isError && <FormError message="Could not load the settings." />}
      {settings.isPending && <PageSkeleton />}
      {settings.data && <Editor key={settings.dataUpdatedAt} settings={settings.data} />}
    </div>
  )
}
