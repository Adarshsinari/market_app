import { keepPreviousData, useMutation, useQuery, useQueryClient } from '@tanstack/react-query'

import { request } from '@/lib/api'

export type ProductStatus = 'DRAFT' | 'ACTIVE' | 'ARCHIVED'
export type VariantStatus = 'ACTIVE' | 'INACTIVE'

export type Variant = {
  id: number
  sku: string
  options: Record<string, string | number>
  price: string
  compare_at_price: string | null
  stock_quantity: number
  status: VariantStatus
}

export type ProductImage = {
  id: number
  url: string
  variant_id: number | null
  sort_order: number
  status: 'ACTIVE' | 'INACTIVE'
}

export type Product = {
  id: number
  category_id: number
  name: string
  slug: string
  description: string
  attributes: Record<string, unknown>
  status: ProductStatus
  variants: Variant[]
  images: ProductImage[]
  created_at: string
  updated_at: string
}

export type VariantPayload = {
  sku?: string
  options?: Record<string, string>
  price?: string
  compare_at_price?: string | null
  stock_quantity?: number
  status?: VariantStatus
}

export type ProductPayload = {
  name?: string
  category_id?: number
  description?: string
  attributes?: Record<string, string>
  status?: ProductStatus
}

export type ProductFilters = {
  q?: string
  status?: string
  category_id?: string
  limit: number
  offset: number
}

type ProductList = { data: Product[]; count: number; next: string | null; previous: string | null }

export function useProducts(filters: ProductFilters) {
  return useQuery({
    queryKey: ['products', filters],
    queryFn: () => request<ProductList>('/products/', { query: filters }),
    placeholderData: keepPreviousData,
  })
}

export function useProduct(id: number) {
  return useQuery({
    queryKey: ['product', id],
    queryFn: async () => (await request<{ data: Product }>(`/products/${id}/`)).data,
  })
}

function useInvalidateProducts() {
  const queryClient = useQueryClient()

  return () => Promise.all([
    queryClient.invalidateQueries({ queryKey: ['products'] }),
    queryClient.invalidateQueries({ queryKey: ['product'] }),
  ])
}

export function useCreateProduct() {
  const invalidate = useInvalidateProducts()

  return useMutation({
    mutationFn: async (payload: ProductPayload & { variants: VariantPayload[] }) =>
      (await request<{ data: Product }>('/products/', { method: 'POST', body: payload })).data,
    onSuccess: invalidate,
  })
}

export function useUpdateProduct(id: number) {
  const invalidate = useInvalidateProducts()

  return useMutation({
    mutationFn: (payload: ProductPayload) =>
      request(`/products/${id}/`, { method: 'PATCH', body: payload }),
    onSuccess: invalidate,
  })
}

export function useArchiveProduct(id: number) {
  const invalidate = useInvalidateProducts()

  return useMutation({
    mutationFn: () => request(`/products/${id}/`, { method: 'DELETE' }),
    onSuccess: invalidate,
  })
}

export function useSaveVariant(productId: number, variantId?: number) {
  const invalidate = useInvalidateProducts()

  return useMutation({
    mutationFn: (payload: VariantPayload) =>
      request(
        variantId
          ? `/products/${productId}/variants/${variantId}/`
          : `/products/${productId}/variants/`,
        { method: variantId ? 'PATCH' : 'POST', body: payload },
      ),
    onSuccess: invalidate,
  })
}

export function useDeactivateVariant(productId: number) {
  const invalidate = useInvalidateProducts()

  return useMutation({
    mutationFn: (variantId: number) =>
      request(`/products/${productId}/variants/${variantId}/`, { method: 'DELETE' }),
    onSuccess: invalidate,
  })
}

export function useUploadImage(productId: number) {
  const invalidate = useInvalidateProducts()

  return useMutation({
    mutationFn: (file: File) => {
      const body = new FormData()
      body.append('image', file)

      return request(`/products/${productId}/images/`, { method: 'POST', body })
    },
    onSuccess: invalidate,
  })
}

export function useUpdateImage(productId: number) {
  const invalidate = useInvalidateProducts()

  return useMutation({
    mutationFn: ({ id, ...payload }: { id: number; variant_id?: number | null; sort_order?: number }) =>
      request(`/products/${productId}/images/${id}/`, { method: 'PATCH', body: payload }),
    onSuccess: invalidate,
  })
}

export function useDeactivateImage(productId: number) {
  const invalidate = useInvalidateProducts()

  return useMutation({
    mutationFn: (id: number) => request(`/products/${productId}/images/${id}/`, { method: 'DELETE' }),
    onSuccess: invalidate,
  })
}
