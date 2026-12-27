import { keepPreviousData, useMutation, useQuery, useQueryClient } from '@tanstack/react-query'

import { request } from '@/lib/api'

const STORE = '/api/store'
const customer = { base: STORE, session: 'customer' } as const

export type PublicReview = { id: number; rating: number; comment: string; author: string; created_at: string }

export type ReviewSummary = {
  average: number | null
  count: number
  stars: Record<'1' | '2' | '3' | '4' | '5', number>
}

export type MyReview = {
  id: number
  rating: number
  comment: string
  status: 'ACTIVE' | 'INACTIVE'
  created_at: string
  updated_at: string
}

export function useProductReviews(slug: string, limit: number) {
  return useQuery({
    queryKey: ['store', 'reviews', slug, limit],
    queryFn: () =>
      request<{ data: PublicReview[]; count: number; summary: ReviewSummary }>(`/products/${slug}/reviews/`, {
        base: STORE,
        auth: false,
        query: { limit },
      }),
    placeholderData: keepPreviousData,
  })
}

/** The signed-in customer's review of a product, and whether they may write one. Turn off when signed out. */
export function useMyReview(slug: string, enabled: boolean) {
  return useQuery({
    queryKey: ['customer', 'review', slug],
    enabled,
    queryFn: async () =>
      (await request<{ data: { can_review: boolean; review: MyReview | null } }>(`/products/${slug}/reviews/mine/`, customer)).data,
  })
}

function useReviewMutation<T>(slug: string, fn: (input: T) => Promise<unknown>) {
  const queryClient = useQueryClient()

  return useMutation({
    mutationFn: fn,
    onSuccess: () =>
      Promise.all([
        queryClient.invalidateQueries({ queryKey: ['customer', 'review', slug] }),
        queryClient.invalidateQueries({ queryKey: ['store', 'reviews', slug] }),
        queryClient.invalidateQueries({ queryKey: ['store', 'product', slug] }),
        queryClient.invalidateQueries({ queryKey: ['store', 'products'] }),
      ]),
  })
}

export function useSaveMyReview(slug: string) {
  return useReviewMutation(slug, (body: { rating: number; comment: string }) =>
    request(`/products/${slug}/reviews/mine/`, { ...customer, method: 'PUT', body }),
  )
}

export function useDeleteMyReview(slug: string) {
  return useReviewMutation(slug, () => request(`/products/${slug}/reviews/mine/`, { ...customer, method: 'DELETE' }))
}

export type AdminReview = {
  id: number
  rating: number
  comment: string
  status: 'ACTIVE' | 'INACTIVE'
  product: { id: number; name: string; slug: string }
  customer: { id: number; name: string | null; email: string | null }
  created_at: string
}

export type AdminReviewFilters = { status?: string; rating?: string; q?: string; limit: number; offset: number }

export function useAdminReviews(filters: AdminReviewFilters) {
  return useQuery({
    queryKey: ['admin', 'reviews', filters],
    queryFn: () => request<{ data: AdminReview[]; count: number }>('/reviews/', { query: filters }),
    placeholderData: keepPreviousData,
  })
}

/** Hide (INACTIVE) or show (ACTIVE) a review on the store. */
export function useSetReviewStatus() {
  const queryClient = useQueryClient()

  return useMutation({
    mutationFn: ({ id, status }: { id: number; status: AdminReview['status'] }) =>
      request(`/reviews/${id}/`, { method: 'PATCH', body: { status } }),
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ['admin', 'reviews'] }),
  })
}
