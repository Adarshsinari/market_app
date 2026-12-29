import { InfoTip } from '@/components/InfoTip'
import { PLACEMENT_LABELS, type Placement } from '@/api/bestsellers'
import { Input, Select } from '@/components/ui/input'

type Props = {
  enabled: boolean
  placement: Placement
  title: string
  defaultTitle: string
  onChange: (changes: { enabled?: boolean; placement?: Placement; title?: string }) => void
}

/** The choices every home page row shares: shown or hidden, where, and its title. */
export function SectionBasics({ enabled, placement, title, defaultTitle, onChange }: Props) {
  return (
    <section className="space-y-4 rounded-lg bg-white p-5 shadow-sm">
      <label className="flex items-center gap-2 text-sm font-medium">
        <input type="checkbox" checked={enabled} onChange={(event) => onChange({ enabled: event.target.checked })} />
        Show This Section On The Home Page
      </label>

      <div className="max-w-sm space-y-1">
        <div className="flex items-center gap-1">
          <label htmlFor="section-title" className="text-sm font-medium">
            Title
          </label>
          <InfoTip label="Title">{`Leave it empty to use the default, "${defaultTitle}".`}</InfoTip>
        </div>
        <Input
          id="section-title"
          maxLength={60}
          placeholder={defaultTitle}
          value={title}
          onChange={(event) => onChange({ title: event.target.value })}
        />
      </div>

      <div className="max-w-sm space-y-1">
        <div className="flex items-center gap-1">
          <label htmlFor="section-placement" className="text-sm font-medium">
            Where On The Home Page
          </label>
          <InfoTip label="Where On The Home Page">Rows in the same place show as Categories, then New arrivals, then Best sellers, then Spotlight.</InfoTip>
        </div>
        <Select id="section-placement" value={placement} onChange={(event) => onChange({ placement: event.target.value as Placement })}>
          {Object.entries(PLACEMENT_LABELS).map(([value, label]) => (
            <option key={value} value={value}>
              {label}
            </option>
          ))}
        </Select>
      </div>
    </section>
  )
}
