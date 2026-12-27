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

/** What the server returns: the choices plus the uploaded picture addresses (null when none). */
export type StoredTheme = StoreTheme & { logo: string | null; favicon: string | null }

export type BrandPicture = 'logo' | 'favicon'

export function useAdminTheme() {
  return useQuery({
    queryKey: ['admin', 'theme'],
    queryFn: async () => (await request<{ data: StoredTheme }>('/theme/')).data,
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

/** Upload, replace (a File) or remove (null) the logo or the favicon. */
export function useBrandPicture(kind: BrandPicture) {
  const queryClient = useQueryClient()

  return useMutation({
    mutationFn: (file: File | null) => {
      if (!file) return request(`/theme/${kind}/`, { method: 'DELETE' })

      const body = new FormData()
      body.append('image', file)
      return request(`/theme/${kind}/`, { method: 'POST', body })
    },
    onSuccess: () =>
      Promise.all([
        queryClient.invalidateQueries({ queryKey: ['admin', 'theme'] }),
        queryClient.invalidateQueries({ queryKey: ['store', 'info'] }),
      ]),
  })
}
