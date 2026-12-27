import { Link, useParams } from 'react-router-dom'

import { useStoreInfo } from '@/api/store'
import { useStorePolicy } from '@/api/policies'

export const POLICIES = [
  { slug: 'copyright', title: 'Copyright' },
  { slug: 'privacy-policy', title: 'Privacy policy' },
  { slug: 'refund-policy', title: 'Refund policy' },
  { slug: 'terms-of-service', title: 'Terms of service' },
  { slug: 'shipping-policy', title: 'Shipping policy' },
]

const YEAR = new Date().getFullYear()

function Page({ title, children }: { title: string; children: React.ReactNode }) {
  return (
    <div className="mx-auto max-w-2xl space-y-3 rounded-lg bg-white p-6 shadow-sm">
      <h1 className="text-2xl font-semibold">{title}</h1>
      {children}
    </div>
  )
}

/** A footer page. Copyright is a fixed line; the others hold the text the store's admin wrote. */
export function PolicyPage() {
  const { slug = '' } = useParams()
  const store = useStoreInfo()
  const policy = POLICIES.find((item) => item.slug === slug)
  const isCopyright = slug === 'copyright'
  const text = useStorePolicy(slug, Boolean(policy) && !isCopyright)

  if (!policy) {
    return (
      <div className="rounded-lg bg-white p-8 text-center">
        <p className="font-medium">Page not found.</p>
        <Link to="/" className="text-sm underline">
          Back to the store
        </Link>
      </div>
    )
  }

  if (isCopyright) {
    return (
      <Page title={policy.title}>
        <p className="text-slate-700">
          © {YEAR} {store.data?.name}. All rights reserved.
        </p>
      </Page>
    )
  }

  if (text.isPending) return <p className="text-sm text-slate-500">Loading…</p>

  return (
    <Page title={policy.title}>
      {text.data?.published ? (
        <p className="whitespace-pre-line text-slate-700">{text.data.content}</p>
      ) : (
        <p className="text-slate-600">
          {store.data?.name ?? 'This store'} has not published its {policy.title.toLowerCase()} yet.
        </p>
      )}
    </Page>
  )
}
