import { Link, useParams } from 'react-router-dom'

import { useStoreInfo } from '@/api/store'

export const POLICIES = [
  { slug: 'copyright', title: 'Copyright' },
  { slug: 'privacy-policy', title: 'Privacy policy' },
  { slug: 'refund-policy', title: 'Refund policy' },
  { slug: 'terms-of-service', title: 'Terms of service' },
  { slug: 'shipping-policy', title: 'Shipping policy' },
]

/** A page for one of the footer links. The text itself is not written yet. */
export function PolicyPage() {
  const { slug } = useParams()
  const store = useStoreInfo()
  const policy = POLICIES.find((item) => item.slug === slug)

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

  return (
    <div className="mx-auto max-w-2xl space-y-3 rounded-lg bg-white p-6 shadow-sm">
      <h1 className="text-2xl font-semibold">{policy.title}</h1>
      <p className="text-slate-600">{store.data?.name ?? 'This store'} has not published its {policy.title.toLowerCase()} yet.</p>
    </div>
  )
}
