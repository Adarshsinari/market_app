import { Eye, EyeOff } from 'lucide-react'
import { useState } from 'react'
import { Link } from 'react-router-dom'

import { useAdminReviews, useSetReviewStatus, type AdminReview } from '@/api/reviews'
import { FormError } from '@/components/Field'
import { Stars } from '@/components/Stars'
import { StatusBadge } from '@/components/ui/badge'
import { Button } from '@/components/ui/button'
import { Input, Select } from '@/components/ui/input'
import { ApiError } from '@/lib/api'
import { formatDateTime } from '@/lib/format'

const PAGE_SIZE = 20

export function ReviewsPage() {
  const [q, setQ] = useState('')
  const [status, setStatus] = useState('')
  const [rating, setRating] = useState('')
  const [offset, setOffset] = useState(0)
  const [problem, setProblem] = useState<string | null>(null)

  const reviews = useAdminReviews({ q, status, rating, limit: PAGE_SIZE, offset })
  const setReviewStatus = useSetReviewStatus()
  const count = reviews.data?.count ?? 0

  const filter = (set: (value: string) => void) => (value: string) => {
    set(value)
    setOffset(0)
  }

  const toggle = async (review: AdminReview) => {
    setProblem(null)

    try {
      await setReviewStatus.mutateAsync({ id: review.id, status: review.status === 'ACTIVE' ? 'INACTIVE' : 'ACTIVE' })
    } catch (error) {
      setProblem(error instanceof ApiError ? error.message : 'Something went wrong. Please try again.')
    }
  }

  return (
    <div className="mx-auto w-full max-w-[100rem] space-y-5">
      <div>
        <h1 className="text-2xl font-semibold">Reviews</h1>
        <p className="text-sm text-slate-500">Reviews appear on your store straight away. Hide any that should not be shown.</p>
      </div>

      <div className="flex flex-wrap gap-2">
        <Input
          className="w-full max-w-sm"
          placeholder="Search comment, product or email"
          aria-label="Search reviews"
          value={q}
          onChange={(event) => filter(setQ)(event.target.value)}
        />
        <Select className="w-36" aria-label="Rating" value={rating} onChange={(event) => filter(setRating)(event.target.value)}>
          <option value="">Any rating</option>
          {[5, 4, 3, 2, 1].map((stars) => (
            <option key={stars} value={stars}>
              {stars} {stars === 1 ? 'star' : 'stars'}
            </option>
          ))}
        </Select>
        <Select className="w-36" aria-label="Status" value={status} onChange={(event) => filter(setStatus)(event.target.value)}>
          <option value="">All</option>
          <option value="ACTIVE">Shown</option>
          <option value="INACTIVE">Hidden</option>
        </Select>
      </div>

      {reviews.isError && <FormError message="Could not load the reviews." />}
      <FormError message={problem} />
      {reviews.data && count === 0 && (
        <p className="rounded-lg bg-white p-8 text-center text-slate-600">No reviews found.</p>
      )}

      <ul className="grid gap-4 xl:grid-cols-2">
        {reviews.data?.data.map((review) => (
          <li key={review.id} className="flex items-start gap-4 rounded-lg bg-white p-5 shadow-sm">
            <div className="min-w-0 flex-1 space-y-1">
              <div className="flex flex-wrap items-center gap-2">
                <Stars value={review.rating} />
                <Link to={`/admin/products/${review.product.id}`} className="font-medium hover:underline">
                  {review.product.name}
                </Link>
                {review.status === 'INACTIVE' && <StatusBadge status="INACTIVE" />}
              </div>
              {review.comment ? (
                <p className="whitespace-pre-line text-sm text-slate-700">{review.comment}</p>
              ) : (
                <p className="text-sm text-slate-400">No comment.</p>
              )}
              <p className="text-xs text-slate-500">
                {review.customer.name || review.customer.email} · {formatDateTime(review.created_at)}
              </p>
            </div>
            <Button variant="outline" size="sm" disabled={setReviewStatus.isPending} onClick={() => void toggle(review)}>
              {review.status === 'ACTIVE' ? <EyeOff size={12} /> : <Eye size={12} />}
              {review.status === 'ACTIVE' ? 'Hide' : 'Show'}
            </Button>
          </li>
        ))}
      </ul>

      {count > PAGE_SIZE && (
        <div className="flex items-center justify-end gap-3 text-sm">
          <span className="text-slate-600">
            {offset + 1}–{Math.min(offset + PAGE_SIZE, count)} of {count}
          </span>
          <Button variant="outline" size="sm" disabled={offset === 0} onClick={() => setOffset(Math.max(0, offset - PAGE_SIZE))}>
            Previous
          </Button>
          <Button variant="outline" size="sm" disabled={offset + PAGE_SIZE >= count} onClick={() => setOffset(offset + PAGE_SIZE)}>
            Next
          </Button>
        </div>
      )}
    </div>
  )
}
