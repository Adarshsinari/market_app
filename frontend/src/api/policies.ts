import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'

import { request } from '@/lib/api'

export type Policy = {
  slug: string
  title: string
  content: string
  published: boolean
  updated_at: string | null
}

export function useStorePolicy(slug: string, enabled = true) {
  return useQuery({
    queryKey: ['store', 'policy', slug],
    enabled,
    queryFn: async () => (await request<{ data: Policy }>(`/policies/${slug}/`, { base: '/api/store', auth: false })).data,
  })
}

export function usePolicies() {
  return useQuery({
    queryKey: ['admin', 'policies'],
    queryFn: async () => (await request<{ data: Policy[] }>('/policies/')).data,
  })
}

export function useSavePolicy(slug: string) {
  const queryClient = useQueryClient()

  return useMutation({
    mutationFn: (content: string) => request(`/policies/${slug}/`, { method: 'PUT', body: { content } }),
    onSuccess: () =>
      Promise.all([
        queryClient.invalidateQueries({ queryKey: ['admin', 'policies'] }),
        queryClient.invalidateQueries({ queryKey: ['store', 'policy', slug] }),
      ]),
  })
}
