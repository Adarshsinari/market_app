import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'

import { request } from '@/lib/api'
import type { BestsellerPick, Placement } from './bestsellers'
import type { StoreProductCard } from './store'

type Row = { enabled: boolean; placement: Placement; title: string; products: StoreProductCard[] }

/** What shoppers see: the Latest row and the Custom row. */
export function useStoreLatest() {
  return useQuery({
    queryKey: ['store', 'latest'],
    queryFn: async () => (await request<{ data: Row }>('/latest/', { base: '/api/store', auth: false })).data,
  })
}

export function useStoreCustom() {
  return useQuery({
    queryKey: ['store', 'custom'],
    queryFn: async () => (await request<{ data: Row }>('/custom/', { base: '/api/store', auth: false })).data,
  })
}

export type LatestSettings = {
  enabled: boolean
  placement: Placement
  /** Empty means the default title. */
  title: string
  default_title: string
  count: number
  count_choices: number[]
}

export type LatestPayload = Pick<LatestSettings, 'enabled' | 'placement' | 'title' | 'count'>

export type CustomSettings = {
  enabled: boolean
  placement: Placement
  title: string
  default_title: string
  limit: number
  picks: BestsellerPick[]
}

export type CustomPayload = { enabled: boolean; placement: Placement; title: string; product_ids: number[] }

export function useLatestSettings() {
  return useQuery({
    queryKey: ['admin', 'latest'],
    queryFn: async () => (await request<{ data: LatestSettings }>('/latest/')).data,
  })
}

export function useSaveLatest() {
  const queryClient = useQueryClient()

  return useMutation({
    mutationFn: (body: LatestPayload) => request('/latest/', { method: 'PUT', body }),
    onSuccess: () =>
      Promise.all([
        queryClient.invalidateQueries({ queryKey: ['admin', 'latest'] }),
        queryClient.invalidateQueries({ queryKey: ['store', 'latest'] }),
      ]),
  })
}

export function useCustomSettings() {
  return useQuery({
    queryKey: ['admin', 'custom'],
    queryFn: async () => (await request<{ data: CustomSettings }>('/custom-section/')).data,
  })
}

export function useSaveCustom() {
  const queryClient = useQueryClient()

  return useMutation({
    mutationFn: (body: CustomPayload) => request('/custom-section/', { method: 'PUT', body }),
    onSuccess: () =>
      Promise.all([
        queryClient.invalidateQueries({ queryKey: ['admin', 'custom'] }),
        queryClient.invalidateQueries({ queryKey: ['store', 'custom'] }),
      ]),
  })
}

/** The Categories row: the shopper side only says whether it shows, where, and its title. */
export type CategoriesRow = { enabled: boolean; placement: Placement; title: string }

export function useStoreCategoriesRow() {
  return useQuery({
    queryKey: ['store', 'categories-section'],
    queryFn: async () => (await request<{ data: CategoriesRow }>('/categories-section/', { base: '/api/store', auth: false })).data,
  })
}

export type CategoriesSettings = CategoriesRow & { default_title: string }

export function useCategoriesSettings() {
  return useQuery({
    queryKey: ['admin', 'categories-section'],
    queryFn: async () => (await request<{ data: CategoriesSettings }>('/categories-section/')).data,
  })
}

export function useSaveCategoriesRow() {
  const queryClient = useQueryClient()

  return useMutation({
    mutationFn: (body: CategoriesRow) => request('/categories-section/', { method: 'PUT', body }),
    onSuccess: () =>
      Promise.all([
        queryClient.invalidateQueries({ queryKey: ['admin', 'categories-section'] }),
        queryClient.invalidateQueries({ queryKey: ['store', 'categories-section'] }),
      ]),
  })
}
