import { useState } from 'react'

import { useAdminTheme, useSaveTheme, type StoreFont, type StoreTheme } from '@/api/theme'
import { FormError } from '@/components/Field'
import { Button } from '@/components/ui/button'
import { Select } from '@/components/ui/input'
import { ApiError } from '@/lib/api'
import { contrast, isHex, readableOn } from '@/lib/colour'
import { FONTS, fontStack } from '@/lib/fonts'

// What a blank colour looks like on the storefront, used for the preview only.
const DEFAULTS: StoreTheme = { background_color: '#f8fafc', surface_color: '#ffffff', text_color: '#0f172a', accent_color: '#0f172a', font: '' }

const FIELDS: { key: keyof StoreTheme; label: string; hint: string }[] = [
  { key: 'background_color', label: 'Page background', hint: 'Behind everything. Replaces the soft pattern.' },
  { key: 'surface_color', label: 'Header, footer and cards', hint: 'The panels that sit on the background.' },
  { key: 'text_color', label: 'Text', hint: 'Headings, prices and body text.' },
  { key: 'accent_color', label: 'Buttons', hint: 'Buttons and the cart count. Their text colour is chosen for you.' },
]

function ColourField({ label, hint, value, fallback, onChange }: { label: string; hint: string; value: string; fallback: string; onChange: (value: string) => void }) {
  return (
    <div className="space-y-1">
      <label className="text-sm font-medium">
        {label}
        <span className="ml-2 inline-flex items-center gap-2 align-middle">
          <input
            type="color"
            aria-label={`${label} colour`}
            className="h-8 w-12 cursor-pointer rounded border border-slate-300 bg-white p-0.5"
            value={isHex(value) ? value : fallback}
            onChange={(event) => onChange(event.target.value)}
          />
        </span>
      </label>
      <p className="text-xs text-slate-500">
        {value ? value : 'Built-in look'} · {hint}{' '}
        {value && (
          <button type="button" className="underline" onClick={() => onChange('')}>
            Use built-in
          </button>
        )}
      </p>
    </div>
  )
}

function Preview({ theme }: { theme: StoreTheme }) {
  const colours = {
    bg: theme.background_color || DEFAULTS.background_color,
    surface: theme.surface_color || DEFAULTS.surface_color,
    text: theme.text_color || DEFAULTS.text_color,
    accent: theme.accent_color || DEFAULTS.accent_color,
  }

  return (
    <div aria-label="Preview" className="overflow-hidden rounded-lg border border-slate-200" style={{ backgroundColor: colours.bg, color: colours.text, fontFamily: fontStack(theme.font) }}>
      <div className="flex items-center justify-between px-4 py-3" style={{ backgroundColor: colours.surface }}>
        <span className="font-semibold">Your store</span>
        <span className="rounded-full px-2 text-xs" style={{ backgroundColor: colours.accent, color: readableOn(colours.accent) }}>
          2
        </span>
      </div>
      <div className="grid grid-cols-2 gap-3 p-4">
        {['Linen shirt', 'Canvas bag'].map((name) => (
          <div key={name} className="space-y-1 rounded-md p-3" style={{ backgroundColor: colours.surface }}>
            <div className="h-14 rounded" style={{ backgroundColor: colours.bg }} />
            <p className="text-sm font-medium">{name}</p>
            <p className="text-sm" style={{ opacity: 0.65 }}>₹1,299.00</p>
            <span className="inline-block rounded-md px-3 py-1 text-xs" style={{ backgroundColor: colours.accent, color: readableOn(colours.accent) }}>
              Add to cart
            </span>
          </div>
        ))}
      </div>
    </div>
  )
}

function Editor({ saved }: { saved: StoreTheme }) {
  const save = useSaveTheme()
  const [theme, setTheme] = useState(saved)
  const [message, setMessage] = useState<{ ok: boolean; text: string } | null>(null)

  const text = theme.text_color || DEFAULTS.text_color
  const warnings = [
    ['the page background', theme.background_color || DEFAULTS.background_color],
    ['the header, footer and cards', theme.surface_color || DEFAULTS.surface_color],
  ].filter(([, colour]) => contrast(text, colour) < 4.5)

  const submit = async () => {
    setMessage(null)

    try {
      await save.mutateAsync(theme)
      setMessage({ ok: true, text: 'Saved. Your store now uses these colours.' })
    } catch (error) {
      setMessage({ ok: false, text: error instanceof ApiError ? error.message : 'Could not save.' })
    }
  }

  return (
    <div className="grid gap-5 lg:grid-cols-[1fr_22rem]">
      <section className="space-y-4 rounded-lg bg-white p-4 shadow-sm">
        {FIELDS.map((field) => (
          <ColourField
            key={field.key}
            label={field.label}
            hint={field.hint}
            value={theme[field.key]}
            fallback={DEFAULTS[field.key]}
            onChange={(value) => setTheme({ ...theme, [field.key]: value })}
          />
        ))}

        <div className="space-y-1">
          <label htmlFor="font" className="text-sm font-medium">
            Font
          </label>
          <Select id="font" className="max-w-xs" value={theme.font} onChange={(event) => setTheme({ ...theme, font: event.target.value as StoreFont })}>
            {FONTS.map((item) => (
              <option key={item.value} value={item.value}>
                {item.label}
              </option>
            ))}
          </Select>
          <p className="text-xs text-slate-500">Uses fonts every device already has, so pages stay fast.</p>
        </div>

        {warnings.length > 0 && (
          <p role="status" className="rounded-md bg-amber-50 p-2 text-sm text-amber-800">
            The text colour is hard to read on {warnings.map(([name]) => name).join(' and ')}. Pick colours that differ more.
          </p>
        )}

        {message && (message.ok ? <p role="status" className="text-sm text-green-700">{message.text}</p> : <FormError message={message.text} />)}

        <div className="flex gap-2">
          <Button onClick={() => void submit()} disabled={save.isPending}>
            {save.isPending ? 'Saving…' : 'Save'}
          </Button>
          <Button variant="outline" onClick={() => setTheme({ background_color: '', surface_color: '', text_color: '', accent_color: '', font: '' })}>
            Reset to built-in look
          </Button>
        </div>
      </section>

      <div className="space-y-2">
        <h2 className="text-sm font-medium">Preview</h2>
        <Preview theme={theme} />
        <p className="text-xs text-slate-500">A rough guide. Open your store to see the real thing.</p>
      </div>
    </div>
  )
}

export function ThemePage() {
  const theme = useAdminTheme()

  return (
    <div className="mx-auto max-w-4xl space-y-4">
      <h1 className="text-2xl font-semibold">Store colours</h1>

      {theme.isError && <FormError message="Could not load the colours." />}
      {theme.isPending && <p className="text-sm text-slate-500">Loading…</p>}
      {theme.data && <Editor key={theme.dataUpdatedAt} saved={theme.data} />}
    </div>
  )
}
