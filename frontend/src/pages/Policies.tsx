import { ExternalLink } from 'lucide-react'
import { useState } from 'react'

import { usePolicies, useSavePolicy, type Policy } from '@/api/policies'
import { PageSkeleton } from '@/components/PageSkeleton'
import { FormError } from '@/components/Field'
import { StatusBadge } from '@/components/ui/badge'
import { Button } from '@/components/ui/button'
import { Textarea } from '@/components/ui/input'
import { ApiError } from '@/lib/api'
import { formatDateTime } from '@/lib/format'
import { cn } from '@/lib/utils'

const MAX_LENGTH = 50000

function Editor({ policy }: { policy: Policy }) {
  const save = useSavePolicy(policy.slug)
  const [text, setText] = useState(policy.content)
  const [message, setMessage] = useState<{ ok: boolean; text: string } | null>(null)

  const changed = text.trim() !== policy.content

  const submit = async () => {
    setMessage(null)

    try {
      await save.mutateAsync(text)
      setMessage({ ok: true, text: text.trim() ? 'Saved. This page is now live on your store.' : 'Saved. The page is no longer published.' })
    } catch (error) {
      setMessage({ ok: false, text: error instanceof ApiError ? (error.fieldErrors.content ?? error.message) : 'Could not save.' })
    }
  }

  return (
    <div className="space-y-3">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <div className="flex items-center gap-2">
          <h2 className="text-lg font-medium">{policy.title}</h2>
          <StatusBadge status={policy.published ? 'ACTIVE' : 'INACTIVE'} />
          <span className="text-xs text-slate-500">{policy.published ? 'Published' : 'Not published'}</span>
        </div>
        <a
          href={`/policies/${policy.slug}`}
          target="_blank"
          rel="noreferrer"
          className="inline-flex items-center gap-1 text-sm underline"
        >
          View on store <ExternalLink size={12} />
        </a>
      </div>

      <label htmlFor="policy-text" className="sr-only">
        {policy.title}
      </label>
      <Textarea
        id="policy-text"
        className="min-h-96 font-mono text-sm"
        maxLength={MAX_LENGTH}
        placeholder={`Write your ${policy.title.toLowerCase()} here. Leave a blank line between paragraphs. Leave it empty to hide the page.`}
        value={text}
        onChange={(event) => setText(event.target.value)}
      />
      <p className="flex justify-between text-xs text-slate-500">
        <span>
          Plain text only. {policy.updated_at ? `Last saved ${formatDateTime(policy.updated_at)}.` : 'Not saved yet.'}
        </span>
        <span>
          {text.length} / {MAX_LENGTH}
        </span>
      </p>

      {message && (message.ok ? <p role="status" className="text-sm text-green-700">{message.text}</p> : <FormError message={message.text} />)}

      <Button onClick={() => void submit()} disabled={save.isPending || !changed}>
        {save.isPending ? 'Saving…' : 'Save'}
      </Button>
    </div>
  )
}

export function PoliciesPage() {
  const policies = usePolicies()
  const [slug, setSlug] = useState('privacy-policy')

  const current = policies.data?.find((policy) => policy.slug === slug)

  return (
    <div className="mx-auto w-full max-w-[100rem] space-y-5">
      <div>
        <h1 className="text-2xl font-semibold">Policies</h1>
        <p className="text-sm text-slate-500">
          The pages linked in your store's footer. A page with no text shows "not published yet" to shoppers.
        </p>
      </div>

      {policies.isError && <FormError message="Could not load the policies." />}
      {policies.isPending && <PageSkeleton />}

      {policies.data && (
        <div className="grid items-start gap-5 lg:grid-cols-[16rem_minmax(0,1fr)]">
          <div role="tablist" aria-label="Policies" className="flex flex-wrap gap-2 lg:flex-col">
            {policies.data.map((policy) => (
              <button
                key={policy.slug}
                type="button"
                role="tab"
                aria-selected={policy.slug === slug}
                onClick={() => setSlug(policy.slug)}
                className={cn(
                  'rounded-md border px-3 py-2 text-sm lg:text-left',
                  policy.slug === slug ? 'border-slate-900 bg-slate-900 text-white' : 'border-slate-300 bg-white hover:bg-slate-100',
                )}
              >
                {policy.title}
                {!policy.published && <span className="ml-1 opacity-60">·</span>}
              </button>
            ))}
          </div>

          <section role="tabpanel" className="rounded-lg bg-white p-5 shadow-sm">
            {/* Keyed so switching tabs, or a save, starts the editor from the stored text. */}
            {current && <Editor key={`${current.slug}-${current.updated_at}`} policy={current} />}
          </section>
        </div>
      )}
    </div>
  )
}
