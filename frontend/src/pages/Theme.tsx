import { Trash2 } from 'lucide-react'
import { useId, useState } from 'react'

import { useAdminTheme, useBrandPicture, useSaveTheme, type BrandPicture, type GradientDirection, type StoreWidth, type StoreTheme, type StoredTheme } from '@/api/theme'
import { DangerIconButton } from '@/components/DangerIconButton'
import { PageSkeleton } from '@/components/PageSkeleton'
import { FormError } from '@/components/Field'
import { InfoTip } from '@/components/InfoTip'
import { Button } from '@/components/ui/button'
import { Select } from '@/components/ui/input'
import { ApiError } from '@/lib/api'
import { contrast, isHex, readableOn } from '@/lib/colour'
import { backgroundStyle, DIRECTION_LABELS, WIDTH_LABELS } from '@/lib/theme'

// What a blank colour looks like on the storefront, used for the preview only.
const DEFAULTS: StoreTheme = {
  banner_width: 'WIDE',
  sections_width: 'WIDE',
  gradient_bg_enabled: false,
  sections_bg_enabled: false,
  background_color: '#f8fafc',
  gradient_bg_color: '#e0f2fe',
  gradient_bg_color3: '#fce7f3',
  gradient_bg_direction: 'DOWN',
  surface_color: '#ffffff',
  text_color: '#0f172a',
  button_color: '#0f172a',
  categories_color: '#ffffff',
  latest_color: '#ffffff',
  bestsellers_color: '#ffffff',
  custom_color: '#ffffff',
}

const BLANK_THEME: StoreTheme = {
  banner_width: 'WIDE', sections_width: 'WIDE',
  gradient_bg_enabled: false, sections_bg_enabled: false,
  background_color: '', gradient_bg_color: '', gradient_bg_color3: '', gradient_bg_direction: 'DOWN', surface_color: '', text_color: '', button_color: '',
  categories_color: '', latest_color: '', bestsellers_color: '', custom_color: '',
}

// A card's title, and the small label above each field inside it.
const CARD_TITLE = 'border-b border-slate-100 pb-3 text-lg font-semibold text-slate-900'
const FIELD_LABEL = 'block text-sm font-medium text-slate-600'

type ColourKey = Exclude<keyof StoreTheme, 'gradient_bg_direction' | 'gradient_bg_enabled' | 'sections_bg_enabled' | 'banner_width' | 'sections_width'>

const FIELDS: { key: ColourKey; label: string; hint: string }[] = [
  { key: 'background_color', label: 'Page Background', hint: 'Behind everything. Replaces the soft pattern.' },
  { key: 'surface_color', label: 'Header, Footer And Cards', hint: 'The panels that sit on the background.' },
  { key: 'text_color', label: 'Text', hint: 'Headings, prices and body text.' },
  { key: 'button_color', label: 'Buttons', hint: 'Buttons and the cart count. Their text colour is chosen for you.' },
]

// Each one is optional and only changes that part of the page.
const SECTIONS: { key: ColourKey; label: string; hint: string }[] = [
  { key: 'categories_color', label: 'Categories Section', hint: 'A band of colour across the full width, behind the home page categories.' },
  { key: 'latest_color', label: 'Latest Section', hint: 'A band of colour across the full width, behind the Latest row.' },
  { key: 'bestsellers_color', label: 'Bestsellers Section', hint: 'A band of colour across the full width, behind the Bestsellers row.' },
  { key: 'custom_color', label: 'Spotlight Section', hint: 'A band of colour across the full width, behind the Spotlight row.' },
]

function ColourField({ label, hint, value, fallback, onChange, clearLabel = 'Use built-in', emptyLabel = 'Built-in look' }: { label: string; hint: string; value: string; fallback: string; onChange: (value: string) => void; clearLabel?: string; emptyLabel?: string }) {
  const id = useId()

  return (
    <div className="space-y-1">
      <label htmlFor={id} className={FIELD_LABEL}>
        {label}
      </label>
      <input
        id={id}
        type="color"
        className="block h-9 w-16 cursor-pointer rounded border border-slate-300 bg-white p-0.5"
        value={isHex(value) ? value : fallback}
        onChange={(event) => onChange(event.target.value)}
      />
      <p className="text-xs text-slate-500">
        {value ? value : emptyLabel} · {hint}{' '}
        {value && (
          <button type="button" className="underline" onClick={() => onChange('')}>
            {clearLabel}
          </button>
        )}
      </p>
    </div>
  )
}

function Preview({ theme }: { theme: StoreTheme }) {
  const colours = {
    header: theme.surface_color || DEFAULTS.surface_color,
    panel: theme.sections_bg_enabled ? theme.latest_color : '',
    bg: theme.background_color || DEFAULTS.background_color,
    surface: theme.surface_color || DEFAULTS.surface_color,
    text: theme.text_color || DEFAULTS.text_color,
    accent: theme.button_color || DEFAULTS.button_color,
  }

  return (
    <div aria-label="Preview" className="overflow-hidden rounded-lg border border-slate-200" style={{ backgroundColor: colours.bg, ...backgroundStyle({ ...theme, gradient_bg_color: theme.gradient_bg_enabled ? theme.gradient_bg_color : '', gradient_bg_color3: theme.gradient_bg_enabled ? theme.gradient_bg_color3 : '' }), color: colours.text }}>
      <div className="flex items-center justify-between px-4 py-3" style={{ backgroundColor: colours.header }}>
        <span className="font-semibold">Your store</span>
        <span className="rounded-full px-2 text-xs" style={{ backgroundColor: colours.accent, color: readableOn(colours.accent) }}>
          2
        </span>
      </div>
      <div className="grid grid-cols-2 gap-3 px-3 py-4" style={colours.panel ? { backgroundColor: colours.panel } : undefined}>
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
      <div className="px-4 py-2 text-center text-xs" style={{ backgroundColor: theme.surface_color || DEFAULTS.surface_color }}>
        Privacy policy · Refund policy
      </div>
    </div>
  )
}

/** The logo or favicon. Saves as soon as a file is chosen, apart from the colours form. */
function BrandUpload({ kind, label, info, current }: { kind: BrandPicture; label: string; info: string; current: string | null }) {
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
      <p className="flex items-center gap-1 text-sm font-medium text-slate-600">
        {label}
        <InfoTip label={label}>{info}</InfoTip>
      </p>
      <div className="flex items-center gap-3">
        <div className="flex h-16 w-28 shrink-0 items-center justify-center overflow-hidden rounded border border-slate-200 bg-slate-50">
          {current && <img src={current} alt="" className="max-h-full max-w-full object-contain" />}
        </div>
        <div className="flex flex-col items-start gap-1.5 text-sm">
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
            <DangerIconButton
              icon={<Trash2 size={14} />}
              label={`Remove ${label.toLowerCase()}`}
              disabled={picture.isPending}
              onClick={() => void change(null)}
            />
          )}
        </div>
      </div>
      <FormError message={problem} />
    </div>
  )
}

function Editor({ saved, pictures }: { saved: StoreTheme; pictures: Pick<StoredTheme, 'logo' | 'favicon'> }) {
  const save = useSaveTheme()
  const [theme, setTheme] = useState(saved)
  const [message, setMessage] = useState<{ ok: boolean; text: string } | null>(null)

  const text = theme.text_color || DEFAULTS.text_color
  // Every colour the text can land on; the optional ones only count once they are set.
  const warnings = [
    ['the page background', theme.background_color || DEFAULTS.background_color],
    ['the second background colour', theme.gradient_bg_enabled ? theme.gradient_bg_color : ''],
    ['the third background colour', theme.gradient_bg_enabled ? theme.gradient_bg_color3 : ''],
    ['the header, footer and cards', theme.surface_color || DEFAULTS.surface_color],
    ...(theme.sections_bg_enabled
      ? [
          ['the categories section', theme.categories_color],
          ['the latest section', theme.latest_color],
          ['the bestsellers section', theme.bestsellers_color],
          ['the spotlight section', theme.custom_color],
        ]
      : []),
  ].filter(([, colour]) => colour && contrast(text, colour) < 4.5)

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
    <div className="grid gap-6 lg:grid-cols-[1fr_24rem]">
      <section className="space-y-4 rounded-lg bg-white p-5 shadow-sm lg:col-span-2">
        <h2 className={CARD_TITLE}>Logo And Favicon</h2>
        <div className="grid gap-5 sm:grid-cols-2">
          <BrandUpload kind="logo" label="Logo" current={pictures.logo} info="Shown in the header instead of your store name. JPEG, PNG or WebP, up to 5 MB. A wide picture on a transparent background works best." />
          <BrandUpload kind="favicon" label="Favicon" current={pictures.favicon} info="The small icon in the browser tab. Use a square picture, at least 64 × 64 pixels (JPEG, PNG or WebP, up to 5 MB)." />
        </div>
      </section>

      <div className="space-y-5">
        <section className="space-y-4 rounded-lg bg-white p-5 shadow-sm">
          <h2 className={CARD_TITLE}>Colours</h2>
          <div className="grid gap-5 sm:grid-cols-2">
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
          </div>
        </section>

        <section className="space-y-4 rounded-lg bg-white p-5 shadow-sm">
          <h2 className={CARD_TITLE}>Home Page Width</h2>
          <div className="grid gap-5 sm:grid-cols-2">
            {([
              ['banner_width', 'Banner', 'How wide the slider at the top of the home page is. Full width runs the pictures edge to edge, without rounded corners.'],
              ['sections_width', 'Sections', 'How wide the content of the rows under the slider is: Categories, Latest, Best sellers and Spotlight. Coloured bands always run across the whole page.'],
            ] as const).map(([key, label, info]) => (
              <div key={key} className="space-y-1">
                <div className="flex items-center gap-1">
                  <label htmlFor={key} className="text-sm font-medium text-slate-600">
                    {label}
                  </label>
                  <InfoTip label={label}>{info}</InfoTip>
                </div>
                <Select id={key} className="max-w-xs" value={theme[key]} onChange={(event) => setTheme({ ...theme, [key]: event.target.value as StoreWidth })}>
                  {Object.entries(WIDTH_LABELS).map(([value, text]) => (
                    <option key={value} value={value}>
                      {text}
                    </option>
                  ))}
                </Select>
              </div>
            ))}
          </div>
        </section>

        <section className="space-y-4 rounded-lg bg-white p-5 shadow-sm">
          <label className={`flex items-center gap-2 ${CARD_TITLE}`}>
            <input type="checkbox" checked={theme.sections_bg_enabled} onChange={(event) => setTheme({ ...theme, sections_bg_enabled: event.target.checked })} />
            Section Colours
          </label>
          {theme.sections_bg_enabled ? (
            <>
              <p className="text-xs text-slate-500">Give one part of the home page its own full-width band of colour. Blank keeps the colours above.</p>
              <div className="grid gap-5 sm:grid-cols-2">
                {SECTIONS.map((field) => (
                  <ColourField
                    key={field.key}
                    label={field.label}
                    hint={field.hint}
                    value={theme[field.key]}
                    fallback={DEFAULTS[field.key]}
                    onChange={(value) => setTheme({ ...theme, [field.key]: value })}
                  />
                ))}
              </div>
            </>
          ) : (
            <p className="text-xs text-slate-500">Switch this on to give the Categories, Latest, Bestsellers and Spotlight rows their own colour.</p>
          )}
        </section>

        <section className="space-y-4 rounded-lg bg-white p-5 shadow-sm">
          <label className={`flex items-center gap-2 ${CARD_TITLE}`}>
            <input type="checkbox" checked={theme.gradient_bg_enabled} onChange={(event) => setTheme({ ...theme, gradient_bg_enabled: event.target.checked })} />
            Gradient Background
          </label>
          {theme.gradient_bg_enabled ? (
            <>
              <p className="text-xs text-slate-500">The page background fades from the page background colour above into the colours here. Use one or two, so the gradient has 2 or 3 colours.</p>
              <div className="grid gap-5 sm:grid-cols-2">
                <ColourField
                  label="Fade Into"
                  hint="The second colour."
                  value={theme.gradient_bg_color}
                  fallback={DEFAULTS.gradient_bg_color}
                  onChange={(value) => setTheme({ ...theme, gradient_bg_color: value })}
                />
                <ColourField
                  label="Then Fade Into (Optional)"
                  hint="A third colour."
                  value={theme.gradient_bg_color3}
                  fallback={DEFAULTS.gradient_bg_color3}
                  clearLabel="Remove"
                  emptyLabel="Not used"
                  onChange={(value) => setTheme({ ...theme, gradient_bg_color3: value })}
                />
                <div className="space-y-1">
                  <label htmlFor="gradient-direction" className={FIELD_LABEL}>
                    Direction
                  </label>
                  <Select
                    id="gradient-direction"
                    className="max-w-xs"
                    value={theme.gradient_bg_direction}
                    onChange={(event) => setTheme({ ...theme, gradient_bg_direction: event.target.value as GradientDirection })}
                  >
                    {Object.entries(DIRECTION_LABELS).map(([value, label]) => (
                      <option key={value} value={value}>
                        {label}
                      </option>
                    ))}
                  </Select>
                </div>
              </div>
              {theme.gradient_bg_color3 && !theme.gradient_bg_color && (
                <p role="status" className="text-xs text-amber-800">Pick the second colour before the third.</p>
              )}
              {theme.gradient_bg_color && !theme.background_color && (
                <p role="status" className="text-xs text-amber-800">Pick a page background colour too: it is where the gradient starts.</p>
              )}
            </>
          ) : (
            <p className="text-xs text-slate-500">Switch this on to fade the page background between two or three colours.</p>
          )}
        </section>

        {warnings.length > 0 && (
          <p role="status" className="rounded-md bg-amber-50 p-2 text-sm text-amber-800">
            The text colour is hard to read on {warnings.map(([name]) => name).join(' and ')}. Pick colours that differ more.
          </p>
        )}

        {message && (message.ok ? <p role="status" className="text-sm text-green-700">{message.text}</p> : <FormError message={message.text} />)}

        <div className="sticky bottom-0 -mx-4 flex items-center justify-between gap-2 border-t border-slate-200 bg-slate-50/90 px-4 py-3 backdrop-blur md:-mx-6 md:px-6">
          <Button onClick={() => void submit()} disabled={save.isPending}>
            {save.isPending ? 'Saving…' : 'Save'}
          </Button>
          <Button variant="outline" onClick={() => setTheme(BLANK_THEME)}>
            Reset To Built-In Look
          </Button>
        </div>
      </div>

      <div className="space-y-2 lg:sticky lg:top-4 lg:self-start">
        <h2 className="text-lg font-semibold text-slate-900">Preview</h2>
        <Preview theme={theme} />
        <p className="text-xs text-slate-500">A rough guide. Open your store to see the real thing.</p>
      </div>
    </div>
  )
}

export function ThemePage() {
  const theme = useAdminTheme()

  return (
    <div className="mx-auto w-full max-w-[100rem] space-y-5">
      <h1 className="text-2xl font-semibold">Colours & Logo</h1>

      {theme.isError && <FormError message="Could not load the colours." />}
      {theme.isPending && <PageSkeleton />}
      {theme.data && (
        // Keyed by the saved choices only, so uploading a picture does not throw away unsaved colour changes.
        <Editor
          key={JSON.stringify(Object.entries(theme.data).filter(([key]) => key !== 'logo' && key !== 'favicon'))}
          saved={theme.data}
          pictures={theme.data}
        />
      )}
    </div>
  )
}
