import { ArrowDown, ArrowUp, Plus, X } from 'lucide-react'
import { useState } from 'react'

import type { BestsellerPick } from '@/api/bestsellers'
import { useProducts } from '@/api/products'
import { DangerIconButton } from '@/components/DangerIconButton'
import { Thumb } from '@/components/Thumb'
import { InfoTip } from '@/components/InfoTip'
import { StatusBadge } from '@/components/ui/badge'
import { Button } from '@/components/ui/button'
import { Input } from '@/components/ui/input'

type Props = {
  picks: BestsellerPick[]
  onChange: (picks: BestsellerPick[]) => void
  limit: number
  /** Shown under the heading. */
  intro: string
  /** Shown when nothing is picked. */
  empty: string
}

/** An ordered list of picked products with a search to add more. Used by Best sellers and Spotlight. */
export function ProductPicks({ picks, onChange, limit, intro, empty }: Props) {
  const [q, setQ] = useState('')

  const search = useProducts({ q, status: 'ACTIVE', category_id: '', limit: 6, offset: 0 })
  const chosen = new Set(picks.map((pick) => pick.id))
  const full = picks.length >= limit

  const move = (index: number, step: -1 | 1) => {
    const next = [...picks]
    const [item] = next.splice(index, 1)
    next.splice(index + step, 0, item)
    onChange(next)
  }

  return (
    <section className="space-y-3 rounded-lg bg-white p-5 shadow-sm">
      <div className="flex items-center gap-1">
        <h2 className="font-medium">Your Picks ({picks.length} of {limit})</h2>
        <InfoTip label="Your Picks">{intro}</InfoTip>
      </div>

      {picks.length === 0 && <p className="text-sm text-slate-500">{empty}</p>}

      <ul className="divide-y divide-slate-100">
        {picks.map((pick, index) => (
          <li key={pick.id} className="flex items-center gap-3 py-3">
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
            <DangerIconButton
              icon={<X size={14} />}
              label={`Remove ${pick.name}`}
              onClick={() => onChange(picks.filter((item) => item.id !== pick.id))}
            />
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
              <li key={product.id} className="flex items-center gap-3 py-3">
                <Thumb src={product.images[0]?.url} />
                <span className="min-w-0 flex-1 truncate text-sm">{product.name}</span>
                <Button
                  variant="outline"
                  size="sm"
                  disabled={full}
                  onClick={() => onChange([...picks, { id: product.id, name: product.name, status: product.status, image: product.images[0]?.url ?? null }])}
                >
                  <Plus size={12} /> Add
                </Button>
              </li>
            ))}
        </ul>
      </div>
    </section>
  )
}
