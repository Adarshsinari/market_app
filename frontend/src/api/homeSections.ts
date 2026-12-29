import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'

import { request } from '@/lib/api'
import type { StoreBanner } from './banners'
import type { BestsellerPick, Placement, StoreBestsellers } from './bestsellers'
import type { StoreProductCard } from './store'

type Row = { enabled: boolean; placement: Placement; title: string; products: StoreProductCard[] }

/** How long the home page parts stay fresh, so showing them after the combined request does not fetch them again. */
const HOME_STALE_MS = 60_000

export type StoreHome = {
  banners: StoreBanner[]
  categories_section: CategoriesRow
  latest: Row
  bestsellers: StoreBestsellers
  custom: Row
}

/**
 * Everything the home page needs in one request. It also puts each part in the cache under its own key,
 * so the slider and the rows (which read their own queries) find their data and ask for nothing more.
 */
export function useStoreHome(enabled = true) {
  const queryClient = useQueryClient()

  return useQuery({
    enabled,
    queryKey: ['store', 'home'],
    staleTime: HOME_STALE_MS,
    queryFn: async () => {
      const home = (await request<{ data: StoreHome }>('/home/', { base: '/api/store', auth: false })).data

      queryClient.setQueryData(['store', 'banners'], home.banners)
      queryClient.setQueryData(['store', 'latest'], home.latest)
      queryClient.setQueryData(['store', 'custom'], home.custom)

      return home
    },
  })
}

/** What shoppers see: the Latest row and the Custom row. */
export function useStoreLatest() {
  return useQuery({
    queryKey: ['store', 'latest'],
    staleTime: HOME_STALE_MS,
    queryFn: async () => (await request<{ data: Row }>('/latest/', { base: '/api/store', auth: false })).data,
  })
}

export function useStoreCustom() {
  return useQuery({
    queryKey: ['store', 'custom'],
    staleTime: HOME_STALE_MS,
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

/** The Categories row, as shoppers see it: whether it shows, where, its title and the tiles. */
export type CategoryTile = { id: number; name: string; slug: string; image: string | null }
export type CategoriesRow = { enabled: boolean; placement: Placement; title: string; categories: CategoryTile[] }

export type CategoryPick = { id: number; name: string; status: string; image: string | null }

export type CategoriesSettings = {
  enabled: boolean
  placement: Placement
  title: string
  default_title: string
  limit: number
  picks: CategoryPick[]
}

export type CategoriesPayload = { enabled: boolean; placement: Placement; title: string; category_ids: number[] }

export function useCategoriesSettings() {
  return useQuery({
    queryKey: ['admin', 'categories-section'],
    queryFn: async () => (await request<{ data: CategoriesSettings }>('/categories-section/')).data,
  })
}

export function useSaveCategoriesRow() {
  const queryClient = useQueryClient()

  return useMutation({
    mutationFn: (body: CategoriesPayload) => request('/categories-section/', { method: 'PUT', body }),
    onSuccess: () =>
      Promise.all([
        queryClient.invalidateQueries({ queryKey: ['admin', 'categories-section'] }),
        queryClient.invalidateQueries({ queryKey: ['store', 'categories-section'] }),
      ]),
  })
}
