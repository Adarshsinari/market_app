import { keepPreviousData, useQuery } from '@tanstack/react-query'

import type { StoredTheme } from './theme'
import { request } from '@/lib/api'

const BASE = '/api/store'

export type StoreCategory = {
  id: number
  name: string
  slug: string
  image: string | null
  children: StoreCategory[]
}

export type StoreProductCard = {
  id: number
  name: string
  slug: string
  price_from: string
  in_stock: boolean
  image: string | null
  rating_avg: number | null
  rating_count: number
}

export type StoreVariant = {
  id: number
  sku: string
  options: Record<string, string | number>
  price: string
  compare_at_price: string | null
  in_stock: boolean
  low_stock: boolean
}

export type StoreProduct = StoreProductCard & {
  description: string
  attributes: Record<string, unknown>
  images: { id: number; url: string; variant_id: number | null }[]
  variants: StoreVariant[]
  category_path: { id: number; name: string; slug: string }[]
}

export type StoreOrdering = 'newest' | 'price_asc' | 'price_desc' | 'rating'

export type StoreProductFilters = {
  category?: string
  q?: string
  ordering: StoreOrdering
  min_price?: string
  max_price?: string
  in_stock?: string
  limit: number
  offset: number
}

type StoreProductList = { data: StoreProductCard[]; count: number }

function get<T>(path: string, query?: Record<string, string | number | undefined>) {
  return request<T>(path, { base: BASE, auth: false, query })
}

export function useStoreInfo() {
  return useQuery({
    queryKey: ['store', 'info'],
    queryFn: async () => (await get<{ data: { name: string; theme: StoredTheme } }>('/')).data,
    staleTime: Infinity,
  })
}

export function useStoreCategories() {
  return useQuery({
    queryKey: ['store', 'categories'],
    queryFn: async () => (await get<{ data: StoreCategory[] }>('/categories/')).data,
  })
}

export function useStoreProducts(filters: StoreProductFilters, enabled = true) {
  return useQuery({
    enabled,
    queryKey: ['store', 'products', filters],
    queryFn: () => get<StoreProductList>('/products/', filters),
    placeholderData: keepPreviousData,
  })
}

export function useStoreProduct(slug: string) {
  return useQuery({
    queryKey: ['store', 'product', slug],
    queryFn: async () => (await get<{ data: StoreProduct }>(`/products/${slug}/`)).data,
  })
}

export function useSimilarProducts(slug: string) {
  return useQuery({
    queryKey: ['store', 'similar', slug],
    queryFn: async () => (await get<{ data: StoreProductCard[] }>(`/products/${slug}/similar/`)).data,
  })
}
