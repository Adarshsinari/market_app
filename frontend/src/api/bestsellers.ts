import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'

import { request } from '@/lib/api'
import type { StoreProductCard } from './store'

/** Where a home page row goes. Rows in the same place show as Latest, Bestsellers, then Custom. */
export type Placement = 'TOP' | 'AFTER_CATEGORIES' | 'BOTTOM'

export const PLACEMENT_LABELS: Record<Placement, string> = {
  TOP: 'At the top, right after the slider',
  AFTER_CATEGORIES: 'After the categories',
  BOTTOM: 'At the bottom, after the other rows',
}

export type StoreBestsellers = { enabled: boolean; placement: Placement; title: string; products: StoreProductCard[] }

export function useStoreBestsellers() {
  return useQuery({
    queryKey: ['store', 'bestsellers'],
    queryFn: async () =>
      (await request<{ data: StoreBestsellers }>('/bestsellers/', { base: '/api/store', auth: false })).data,
  })
}

export type BestsellerPick = { id: number; name: string; status: string; image: string | null }

export type BestsellerSettings = {
  enabled: boolean
  placement: Placement
  /** Empty means the default title. */
  title: string
  default_title: string
  limit: number
  picks: BestsellerPick[]
}

export type BestsellerPayload = { enabled: boolean; placement: Placement; title: string; product_ids: number[] }

export function useBestsellerSettings() {
  return useQuery({
    queryKey: ['admin', 'bestsellers'],
    queryFn: async () => (await request<{ data: BestsellerSettings }>('/bestsellers/')).data,
  })
}

export function useSaveBestsellers() {
  const queryClient = useQueryClient()

  return useMutation({
    mutationFn: (body: BestsellerPayload) => request('/bestsellers/', { method: 'PUT', body }),
    onSuccess: () =>
      Promise.all([
        queryClient.invalidateQueries({ queryKey: ['admin', 'bestsellers'] }),
        queryClient.invalidateQueries({ queryKey: ['store', 'bestsellers'] }),
      ]),
  })
}
