import { ArrowDown, ArrowUp, Plus, X } from 'lucide-react'
import { useState } from 'react'

import {
  PLACEMENT_LABELS,
  useBestsellerSettings,
  useSaveBestsellers,
  type BestsellerPick,
  type BestsellerSettings,
  type Placement,
} from '@/api/bestsellers'
import { useProducts } from '@/api/products'
import { PageSkeleton } from '@/components/PageSkeleton'
import { FormError } from '@/components/Field'
import { Thumb } from '@/components/Thumb'
import { StatusBadge } from '@/components/ui/badge'
import { Button } from '@/components/ui/button'
import { Input, Select } from '@/components/ui/input'
import { ApiError } from '@/lib/api'

function Editor({ settings }: { settings: BestsellerSettings }) {
  const save = useSaveBestsellers()
  const [enabled, setEnabled] = useState(settings.enabled)
  const [placement, setPlacement] = useState<Placement>(settings.placement)
  const [picks, setPicks] = useState<BestsellerPick[]>(settings.picks)
  const [q, setQ] = useState('')
  const [message, setMessage] = useState<{ ok: boolean; text: string } | null>(null)

  const search = useProducts({ q, status: 'ACTIVE', category_id: '', limit: 6, offset: 0 })
  const chosen = new Set(picks.map((pick) => pick.id))
  const full = picks.length >= settings.limit

  const move = (index: number, step: -1 | 1) =>
    setPicks((current) => {
      const next = [...current]
      const [item] = next.splice(index, 1)
      next.splice(index + step, 0, item)
      return next
    })

  const submit = async () => {
    setMessage(null)

    try {
      await save.mutateAsync({ enabled, placement, product_ids: picks.map((pick) => pick.id) })
      setMessage({ ok: true, text: 'Saved. Your store now shows these bestsellers.' })
    } catch (error) {
      setMessage({ ok: false, text: error instanceof ApiError ? (error.fieldErrors.product_ids ?? error.message) : 'Could not save.' })
    }
  }

  return (
    <div className="space-y-5">
      <section className="space-y-4 rounded-lg bg-white p-4 shadow-sm">
        <label className="flex items-center gap-2 text-sm font-medium">
          <input type="checkbox" checked={enabled} onChange={(event) => setEnabled(event.target.checked)} />
          Show the Bestsellers section on the home page
        </label>
        <div className="max-w-sm space-y-1">
          <label htmlFor="placement" className="text-sm font-medium">
            Where on the home page
          </label>
          <Select id="placement" value={placement} onChange={(event) => setPlacement(event.target.value as Placement)}>
            {Object.entries(PLACEMENT_LABELS).map(([value, label]) => (
              <option key={value} value={value}>
                {label}
              </option>
            ))}
          </Select>
        </div>
      </section>

      <section className="space-y-3 rounded-lg bg-white p-4 shadow-sm">
        <div>
          <h2 className="font-medium">Your picks ({picks.length} of {settings.limit})</h2>
          <p className="text-sm text-slate-500">
            Picked products come first, in this order. If there is room left, the products that sold the most fill it
            automatically.
          </p>
        </div>

        {picks.length === 0 && <p className="text-sm text-slate-500">Nothing picked: the top sellers are shown.</p>}

        <ul className="divide-y divide-slate-100">
          {picks.map((pick, index) => (
            <li key={pick.id} className="flex items-center gap-3 py-2">
              <span className="w-5 text-sm text-slate-400">{index + 1}</span>
              <Thumb src={pick.image} />
              <span className="min-w-0 flex-1 truncate text-sm font-medium">{pick.name}</span>
              {pick.status !== 'ACTIVE' && <StatusBadge status={pick.status} />}
              <Button variant="ghost" size="sm" aria-label="Move up" disabled={index === 0} onClick={() => move(index, -1)}>
                <ArrowUp size={14} />
              </Button>
              <Button variant="ghost" size="sm" aria-label="Move down" disabled={index === picks.length - 1} onClick={() => move(index, 1)}>
                <ArrowDown size={14} />
              </Button>
              <Button variant="ghost" size="sm" aria-label={`Remove ${pick.name}`} onClick={() => setPicks(picks.filter((item) => item.id !== pick.id))}>
                <X size={14} />
              </Button>
            </li>
          ))}
        </ul>

        <div className="space-y-2 border-t border-slate-100 pt-3">
          <Input
            type="search"
            className="max-w-sm"
            placeholder="Search products to add"
            aria-label="Search products to add"
            value={q}
            onChange={(event) => setQ(event.target.value)}
          />
          {full && <p className="text-xs text-slate-500">You have picked the most you can. Remove one to add another.</p>}
          <ul className="divide-y divide-slate-100">
            {search.data?.data
              .filter((product) => !chosen.has(product.id))
              .map((product) => (
                <li key={product.id} className="flex items-center gap-3 py-2">
                  <Thumb src={product.images[0]?.url} />
                  <span className="min-w-0 flex-1 truncate text-sm">{product.name}</span>
                  <Button
                    variant="outline"
                    size="sm"
                    disabled={full}
                    onClick={() =>
                      setPicks([...picks, { id: product.id, name: product.name, status: product.status, image: product.images[0]?.url ?? null }])
                    }
                  >
                    <Plus size={12} /> Add
                  </Button>
                </li>
              ))}
          </ul>
        </div>
      </section>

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
    <div className="mx-auto max-w-3xl space-y-4">
      <h1 className="text-2xl font-semibold">Bestsellers</h1>

      {settings.isError && <FormError message="Could not load the settings." />}
      {settings.isPending && <PageSkeleton />}
      {settings.data && <Editor key={settings.dataUpdatedAt} settings={settings.data} />}
    </div>
  )
}
