import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'

import { request } from '@/lib/api'

export type Category = {
  id: number
  parent_id: number | null
  name: string
  slug: string
  image: string | null
  sort_order: number
  status: 'ACTIVE' | 'INACTIVE'
}

export type CategoryNode = Category & { children: CategoryNode[] }

export type CategoryPayload = {
  name?: string
  parent_id?: number | null
  sort_order?: number
  status?: Category['status']
}

export const MAX_CATEGORY_DEPTH = 3

export type FlatCategory = { node: CategoryNode; depth: number }

/** The tree as one list in display order, top level at depth 1. */
export function flattenCategories(nodes: CategoryNode[], depth = 1): FlatCategory[] {
  return nodes.flatMap((node) => [{ node, depth }, ...flattenCategories(node.children, depth + 1)])
}

export function useCategories() {
  return useQuery({
    queryKey: ['categories'],
    queryFn: async () => (await request<{ data: CategoryNode[] }>('/categories/')).data,
  })
}

export function useSaveCategory(id?: number) {
  const queryClient = useQueryClient()

  return useMutation({
    mutationFn: (payload: CategoryPayload) =>
      request(id ? `/categories/${id}/` : '/categories/', {
        method: id ? 'PATCH' : 'POST',
        body: payload,
      }),
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ['categories'] }),
  })
}

export function useDeactivateCategory() {
  const queryClient = useQueryClient()

  return useMutation({
    mutationFn: (id: number) => request(`/categories/${id}/`, { method: 'DELETE' }),
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ['categories'] }),
  })
}

/** Upload, replace (a File) or remove (null) the category's picture. */
export function useCategoryImage(id: number) {
  const queryClient = useQueryClient()

  return useMutation({
    mutationFn: (file: File | null) => {
      if (!file) return request(`/categories/${id}/image/`, { method: 'DELETE' })

      const body = new FormData()
      body.append('image', file)
      return request(`/categories/${id}/image/`, { method: 'POST', body })
    },
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ['categories'] }),
  })
}
