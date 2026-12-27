import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'

import { request } from '@/lib/api'

export type StoreFont = '' | 'SERIF' | 'HUMANIST' | 'MONO' | 'ROUNDED'

/** Colours are "#rrggbb"; an empty string means the built-in look. */
export type StoreTheme = {
  background_color: string
  surface_color: string
  text_color: string
  accent_color: string
  font: StoreFont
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
