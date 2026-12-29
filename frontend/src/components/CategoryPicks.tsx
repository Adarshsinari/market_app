import { ArrowDown, ArrowUp, X } from 'lucide-react'

import { flattenCategories, useCategories } from '@/api/categories'
import type { CategoryPick } from '@/api/homeSections'
import { DangerIconButton } from '@/components/DangerIconButton'
import { InfoTip } from '@/components/InfoTip'
import { Thumb } from '@/components/Thumb'
import { StatusBadge } from '@/components/ui/badge'
import { Button } from '@/components/ui/button'
import { Select } from '@/components/ui/input'

type Props = {
  picks: CategoryPick[]
  onChange: (picks: CategoryPick[]) => void
  limit: number
}

/** An ordered list of the categories shown as tiles, with a menu to add more. Empty means all top level categories. */
export function CategoryPicks({ picks, onChange, limit }: Props) {
  const categories = useCategories()
  const chosen = new Set(picks.map((pick) => pick.id))
  const full = picks.length >= limit

  const options = flattenCategories(categories.data ?? [])
    .filter(({ node }) => node.status === 'ACTIVE' && !chosen.has(node.id))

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
        <InfoTip label="Your Picks">
          Shown as tiles in this order. Any category can be picked, including subcategories. With nothing picked, every top level category is
          shown automatically.
        </InfoTip>
      </div>

      {picks.length === 0 && <p className="text-sm text-slate-500">Nothing picked, so all your top level categories show.</p>}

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

      <div className="max-w-sm space-y-1 border-t border-slate-100 pt-3">
        <label htmlFor="category-pick" className="text-sm font-medium">
          Add A Category
        </label>
        <Select
          id="category-pick"
          value=""
          disabled={full || categories.isPending}
          onChange={(event) => {
            const found = options.find(({ node }) => node.id === Number(event.target.value))

            if (found) onChange([...picks, { id: found.node.id, name: found.node.name, status: found.node.status, image: found.node.image }])
          }}
        >
          <option value="">{full ? `You have picked ${limit} already` : options.length === 0 ? 'No more active categories' : 'Choose a category…'}</option>
          {options.map(({ node, depth }) => (
            <option key={node.id} value={node.id}>
              {`${'– '.repeat(depth - 1)}${node.name}`}
            </option>
          ))}
        </Select>
      </div>
    </section>
  )
}
