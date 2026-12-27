import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'

import { request } from '@/lib/api'
import type { StoreProductCard } from './store'

export type Placement = 'TOP' | 'AFTER_CATEGORIES' | 'AFTER_LATEST'

export const PLACEMENT_LABELS: Record<Placement, string> = {
  TOP: 'At the top, right after the slider',
  AFTER_CATEGORIES: 'After the categories',
  AFTER_LATEST: 'After the Latest row',
}

export type StoreBestsellers = { enabled: boolean; placement: Placement; products: StoreProductCard[] }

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
  limit: number
  picks: BestsellerPick[]
}

export type BestsellerPayload = { enabled: boolean; placement: Placement; product_ids: number[] }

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
