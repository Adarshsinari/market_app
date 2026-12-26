import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'

import { request } from '@/lib/api'

export type SavedAddress = {
  id: number
  name: string
  phone: string
  line1: string
  line2: string
  city: string
  state: string
  pincode: string
  is_default: boolean
}

export type AddressInput = Omit<SavedAddress, 'id' | 'is_default'> & { is_default?: boolean }

const customer = { session: 'customer', base: '/api/users' } as const

export function useAddresses() {
  return useQuery({
    queryKey: ['customer', 'addresses'],
    queryFn: async () => (await request<{ data: SavedAddress[] }>('/addresses/', customer)).data,
  })
}

/** Saves a new address, or changes the one with this id. */
export function useSaveAddress(id?: number) {
  const queryClient = useQueryClient()

  return useMutation({
    mutationFn: async (body: Partial<AddressInput>) =>
      (
        await request<{ data: SavedAddress }>(id ? `/addresses/${id}/` : '/addresses/', {
          ...customer,
          method: id ? 'PATCH' : 'POST',
          body,
        })
      ).data,
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ['customer', 'addresses'] }),
  })
}

export function useDeleteAddress() {
  const queryClient = useQueryClient()

  return useMutation({
    mutationFn: (id: number) => request(`/addresses/${id}/`, { ...customer, method: 'DELETE' }),
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ['customer', 'addresses'] }),
  })
}
