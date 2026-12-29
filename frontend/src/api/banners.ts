import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'

import { request } from '@/lib/api'

export type StoreBanner = {
  id: number
  title: string
  subtitle: string
  button_label: string
  link: string
  image: string
}

export type Banner = StoreBanner & { sort_order: number; status: 'ACTIVE' | 'INACTIVE' }

export function useStoreBanners() {
  return useQuery({
    queryKey: ['store', 'banners'],
    staleTime: 60_000,
    queryFn: async () => (await request<{ data: StoreBanner[] }>('/banners/', { base: '/api/store', auth: false })).data,
  })
}

export function useBanners() {
  return useQuery({
    queryKey: ['admin', 'banners'],
    queryFn: async () => (await request<{ data: Banner[] }>('/banners/')).data,
  })
}

export type BannerFields = {
  title?: string
  subtitle?: string
  button_label?: string
  link?: string
  status?: Banner['status']
  sort_order?: number
}

function useBannerMutation<T>(fn: (input: T) => Promise<unknown>) {
  const queryClient = useQueryClient()

  return useMutation({
    mutationFn: fn,
    onSuccess: () => Promise.all([
      queryClient.invalidateQueries({ queryKey: ['admin', 'banners'] }),
      queryClient.invalidateQueries({ queryKey: ['store', 'banners'] }),
    ]),
  })
}

function toForm(fields: BannerFields, image?: File | null) {
  const body = new FormData()

  for (const [key, value] of Object.entries(fields)) {
    if (value !== undefined) body.append(key, String(value))
  }
  if (image) body.append('image', image)

  return body
}

/** Creates a banner, or edits one when `id` is given (the picture is optional then). */
export function useSaveBanner(id?: number) {
  return useBannerMutation(({ fields, image }: { fields: BannerFields; image?: File | null }) =>
    request(id ? `/banners/${id}/` : '/banners/', {
      method: id ? 'PATCH' : 'POST',
      body: toForm(fields, image),
    }),
  )
}

/** Small changes: order and showing or hiding. */
export function useUpdateBanner() {
  return useBannerMutation(({ id, fields }: { id: number; fields: BannerFields }) =>
    request(`/banners/${id}/`, { method: 'PATCH', body: fields }),
  )
}
