import { useState } from 'react'

import { useAdminTheme, useBrandPicture, useSaveTheme, type BrandPicture, type StoreFont, type StoreTheme, type StoredTheme } from '@/api/theme'
import { PageSkeleton } from '@/components/PageSkeleton'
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

/** The logo or favicon. Saves as soon as a file is chosen, apart from the colours form. */
function BrandUpload({ kind, label, hint, current }: { kind: BrandPicture; label: string; hint: string; current: string | null }) {
  const picture = useBrandPicture(kind)
  const [problem, setProblem] = useState<string | null>(null)

  const change = async (file: File | null) => {
    setProblem(null)

    try {
      await picture.mutateAsync(file)
    } catch (error) {
      setProblem(error instanceof ApiError ? (error.fieldErrors.image ?? error.message) : 'Could not save the picture.')
    }
  }

  return (
    <div className="space-y-2">
      <p className="text-sm font-medium">{label}</p>
      <div className="flex items-center gap-3">
        <div className="flex h-16 w-28 shrink-0 items-center justify-center overflow-hidden rounded border border-slate-200 bg-slate-50">
          {current && <img src={current} alt="" className="max-h-full max-w-full object-contain" />}
        </div>
        <div className="space-y-1 text-sm">
          <input
            type="file"
            accept="image/jpeg,image/png,image/webp"
            aria-label={label}
            disabled={picture.isPending}
            onChange={(event) => {
              const file = event.target.files?.[0]
              event.target.value = ''
              if (file) void change(file)
            }}
          />
          {current && (
            <button type="button" className="block underline" disabled={picture.isPending} onClick={() => void change(null)}>
              Remove {label.toLowerCase()}
            </button>
          )}
        </div>
      </div>
      <p className="text-xs text-slate-500">{hint}</p>
      <FormError message={problem} />
    </div>
  )
}

function Editor({ saved, pictures }: { saved: StoreTheme; pictures: Pick<StoredTheme, 'logo' | 'favicon'> }) {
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
      <section className="space-y-4 rounded-lg bg-white p-4 shadow-sm lg:col-span-2">
        <h2 className="font-medium">Logo and favicon</h2>
        <div className="grid gap-5 sm:grid-cols-2">
          <BrandUpload kind="logo" label="Logo" current={pictures.logo} hint="Replaces the store name in the header. JPEG, PNG or WebP, up to 5 MB. A wide picture on a transparent background works best." />
          <BrandUpload kind="favicon" label="Favicon" current={pictures.favicon} hint="The small icon in the browser tab. Use a square picture, at least 64 × 64 pixels." />
        </div>
      </section>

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

        <div className="sticky bottom-0 -mx-4 -mb-4 flex gap-2 rounded-b-lg border-t border-slate-200 bg-white/90 px-4 py-3 backdrop-blur">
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
      <h1 className="text-2xl font-semibold">Store look</h1>

      {theme.isError && <FormError message="Could not load the colours." />}
      {theme.isPending && <PageSkeleton />}
      {theme.data && (
        // Keyed by the saved choices only, so uploading a picture does not throw away unsaved colour changes.
        <Editor
          key={[theme.data.background_color, theme.data.surface_color, theme.data.text_color, theme.data.accent_color, theme.data.font].join('|')}
          saved={theme.data}
          pictures={theme.data}
        />
      )}
    </div>
  )
}
