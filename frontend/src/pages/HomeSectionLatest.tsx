import { useState } from 'react'

import type { Placement } from '@/api/bestsellers'
import { useLatestSettings, useSaveLatest, type LatestSettings } from '@/api/homeSections'
import { FormError } from '@/components/Field'
import { InfoTip } from '@/components/InfoTip'
import { PageSkeleton } from '@/components/PageSkeleton'
import { SectionBasics } from '@/components/SectionBasics'
import { Button } from '@/components/ui/button'
import { Select } from '@/components/ui/input'
import { ApiError } from '@/lib/api'

function Editor({ settings }: { settings: LatestSettings }) {
  const save = useSaveLatest()
  const [enabled, setEnabled] = useState(settings.enabled)
  const [placement, setPlacement] = useState<Placement>(settings.placement)
  const [title, setTitle] = useState(settings.title)
  const [count, setCount] = useState(settings.count)
  const [message, setMessage] = useState<{ ok: boolean; text: string } | null>(null)

  const submit = async () => {
    setMessage(null)

    try {
      await save.mutateAsync({ enabled, placement, title, count })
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

        <section className="space-y-2 rounded-lg bg-white p-5 shadow-sm">
          <div className="max-w-sm space-y-1">
            <div className="flex items-center gap-1">
              <label htmlFor="latest-count" className="text-sm font-medium">
                How Many Products
              </label>
              <InfoTip label="How Many Products">This row always shows your newest products, so there is nothing to pick.</InfoTip>
            </div>
            <Select id="latest-count" value={count} onChange={(event) => setCount(Number(event.target.value))}>
              {settings.count_choices.map((choice) => (
                <option key={choice} value={choice}>
                  {choice}
                </option>
              ))}
            </Select>
          </div>
        </section>
      </div>

      {message && (message.ok ? <p role="status" className="text-sm text-green-700">{message.text}</p> : <FormError message={message.text} />)}

      <Button onClick={() => void submit()} disabled={save.isPending}>
        {save.isPending ? 'Saving…' : 'Save'}
      </Button>
    </div>
  )
}

export function HomeSectionLatestPage() {
  const settings = useLatestSettings()

  return (
    <div className="mx-auto w-full max-w-[100rem] space-y-5">
      <h1 className="text-2xl font-semibold">New Arrivals</h1>

      {settings.isError && <FormError message="Could not load the settings." />}
      {settings.isPending && <PageSkeleton />}
      {settings.data && <Editor key={settings.dataUpdatedAt} settings={settings.data} />}
    </div>
  )
}
