import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'

import { request } from '@/lib/api'

/** "#rrggbb", or an empty string for the built-in look. */
export type StoreTheme = {
  background_color: string
  surface_color: string
  text_color: string
  accent_color: string
}

export function useAdminTheme() {
  return useQuery({
    queryKey: ['admin', 'theme'],
    queryFn: async () => (await request<{ data: StoreTheme }>('/theme/')).data,
  })
}

export function useSaveTheme() {
  const queryClient = useQueryClient()

  return useMutation({
    mutationFn: (body: StoreTheme) => request('/theme/', { method: 'PUT', body }),
    onSuccess: () =>
      Promise.all([
        queryClient.invalidateQueries({ queryKey: ['admin', 'theme'] }),
        queryClient.invalidateQueries({ queryKey: ['store', 'info'] }),
      ]),
  })
}
