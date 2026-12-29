import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'

import { request } from '@/lib/api'

/** Colours are "#rrggbb"; an empty string means the built-in look. */
export type StoreWidth = 'NARROW' | 'STANDARD' | 'WIDE' | 'FULL'

export type GradientDirection = 'DOWN' | 'RIGHT' | 'DIAGONAL'

export type StoreTheme = {
  /** How wide the home page slider and the home page rows are. */
  banner_width: StoreWidth
  sections_width: StoreWidth
  /** Switches. The colours behind an off switch are kept, but the store ignores them. */
  gradient_bg_enabled: boolean
  sections_bg_enabled: boolean
  background_color: string
  /** With this set, the background fades from the first colour to this one. */
  gradient_bg_color: string
  gradient_bg_color3: string
  gradient_bg_direction: GradientDirection
  surface_color: string
  text_color: string
  button_color: string
  /** Optional colours for one part of the home page. */
  categories_color: string
  latest_color: string
  bestsellers_color: string
  custom_color: string
}

/** The parts of the home page that can have their own colour. */
export type SectionColour = 'categories_color' | 'latest_color' | 'bestsellers_color' | 'custom_color'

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
