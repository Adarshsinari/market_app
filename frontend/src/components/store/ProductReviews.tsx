import { useState } from 'react'
import { Link, useLocation } from 'react-router-dom'

import { useDeleteMyReview, useMyReview, useProductReviews, useSaveMyReview, type MyReview } from '@/api/reviews'
import { FormError } from '@/components/Field'
import { Stars, StarInput } from '@/components/Stars'
import { Button } from '@/components/ui/button'
import { Textarea } from '@/components/ui/input'
import { ApiError } from '@/lib/api'
import { useCustomer } from '@/lib/customerAuth'
import { formatDateTime } from '@/lib/format'

const PAGE = 5

function ReviewForm({ slug }: { slug: string }) {
  const mine = useMyReview(slug, true)

  if (mine.isPending) return <p className="text-sm text-slate-500">Loading…</p>

  if (!mine.data?.can_review) {
    return <p className="text-sm text-slate-600">Only customers who bought this product can review it.</p>
  }

  // Keyed so the form starts from the saved review each time it changes.
  return <ReviewEditor key={mine.data.review?.updated_at ?? 'new'} slug={slug} existing={mine.data.review} />
}

function ReviewEditor({ slug, existing }: { slug: string; existing: MyReview | null }) {
  const save = useSaveMyReview(slug)
  const remove = useDeleteMyReview(slug)

  const [rating, setRating] = useState(existing?.rating ?? 0)
  const [comment, setComment] = useState(existing?.comment ?? '')
  const [message, setMessage] = useState<{ ok: boolean; text: string } | null>(null)

  const submit = async () => {
    setMessage(null)

    if (rating === 0) {
      setMessage({ ok: false, text: 'Choose a star rating.' })
      return
    }

    try {
      await save.mutateAsync({ rating, comment })
      setMessage({ ok: true, text: existing ? 'Your review was updated.' : 'Thank you for your review!' })
    } catch (error) {
      const text = error instanceof ApiError ? (error.fieldErrors.comment ?? error.fieldErrors.rating ?? error.message) : 'Could not save your review.'
      setMessage({ ok: false, text })
    }
  }

  const deleteReview = async () => {
    setMessage(null)

    try {
      await remove.mutateAsync(undefined)
      setRating(0)
      setComment('')
    } catch {
      setMessage({ ok: false, text: 'Could not delete your review.' })
    }
  }

  return (
    <div className="space-y-3 rounded-lg bg-slate-50 p-4">
      <h3 className="font-medium">{existing ? 'Your review' : 'Write a review'}</h3>
      {existing?.status === 'INACTIVE' && (
        <p className="text-sm text-amber-700">The store has hidden your review, so other shoppers cannot see it.</p>
      )}
      <StarInput value={rating} onChange={setRating} />
      <div className="space-y-1">
        <label htmlFor="review-comment" className="sr-only">
          Your comment
        </label>
        <Textarea
          id="review-comment"
          maxLength={1000}
          placeholder="Tell others what you think (optional)"
          value={comment}
          onChange={(event) => setComment(event.target.value)}
        />
        <p className="text-right text-xs text-slate-500">{comment.length} / 1000</p>
      </div>
      {message && (message.ok ? <p role="status" className="text-sm text-green-700">{message.text}</p> : <FormError message={message.text} />)}
      <div className="flex gap-2">
        <Button onClick={() => void submit()} disabled={save.isPending}>
          {save.isPending ? 'Saving…' : existing ? 'Update review' : 'Submit review'}
        </Button>
        {existing && (
          <Button variant="outline" onClick={() => void deleteReview()} disabled={remove.isPending}>
            Delete my review
          </Button>
        )}
      </div>
    </div>
  )
}

/** Ratings summary, the reviews, and the form for customers who bought the product. */
export function ProductReviews({ slug }: { slug: string }) {
  const [limit, setLimit] = useState(PAGE)
  const reviews = useProductReviews(slug, limit)
  const { customer } = useCustomer()
  const location = useLocation()

  const summary = reviews.data?.summary
  const count = reviews.data?.count ?? 0

  return (
    <section id="reviews" aria-labelledby="reviews-heading" className="space-y-4 rounded-lg bg-white p-5 shadow-sm">
      <h2 id="reviews-heading" className="text-xl font-semibold">
        Ratings and reviews
      </h2>

      {reviews.isError && <FormError message="Could not load the reviews." />}

      {summary && summary.count > 0 && summary.average !== null && (
        <div className="flex flex-wrap items-center gap-6">
          <div>
            <p className="text-4xl font-semibold">{summary.average.toFixed(1)}</p>
            <Stars value={summary.average} size={18} />
            <p className="text-sm text-slate-500">
              {summary.count} {summary.count === 1 ? 'review' : 'reviews'}
            </p>
          </div>
          <ul className="min-w-48 flex-1 space-y-1 text-sm">
            {(['5', '4', '3', '2', '1'] as const).map((star) => (
              <li key={star} className="flex items-center gap-2">
                <span className="w-6">{star}★</span>
                <span className="h-2 flex-1 overflow-hidden rounded bg-slate-100">
                  <span className="block h-full bg-amber-400" style={{ width: `${(summary.stars[star] / summary.count) * 100}%` }} />
                </span>
                <span className="w-6 text-right text-slate-500">{summary.stars[star]}</span>
              </li>
            ))}
          </ul>
        </div>
      )}

      {summary && summary.count === 0 && <p className="text-sm text-slate-500">No reviews yet. Be the first to review this product.</p>}

      {customer ? (
        <ReviewForm slug={slug} />
      ) : (
        <p className="text-sm text-slate-600">
          <Link to="/login" state={{ from: location.pathname }} className="underline">
            Log in
          </Link>{' '}
          to review this product if you have bought it.
        </p>
      )}

      <ul className="divide-y divide-slate-100">
        {reviews.data?.data.map((review) => (
          <li key={review.id} className="space-y-1 py-3">
            <div className="flex flex-wrap items-center gap-2">
              <Stars value={review.rating} />
              <span className="text-sm font-medium">{review.author}</span>
              <span className="rounded-full bg-green-100 px-2 py-0.5 text-xs text-green-800">Verified purchase</span>
              <span className="text-xs text-slate-500">{formatDateTime(review.created_at)}</span>
            </div>
            {review.comment && <p className="whitespace-pre-line text-sm text-slate-700">{review.comment}</p>}
          </li>
        ))}
      </ul>

      {count > limit && (
        <Button variant="outline" onClick={() => setLimit(limit + PAGE)}>
          Show more reviews
        </Button>
      )}
    </section>
  )
}
