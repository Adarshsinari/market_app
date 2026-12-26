import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'

import { request } from '@/lib/api'

export type Client = {
  id: number
  name: string
  email: string
  domain: string
  status: 'ACTIVE' | 'INACTIVE'
  created_at: string
  counts: { products: number; orders: number; customers: number }
  admin: {
    id: number
    name: string
    email: string
    status: string
    last_login_at: string | null
  } | null
}

export type ClientCreatePayload = {
  name: string
  email: string
  domain: string
  admin_name: string
  admin_email: string
}

export type ClientEditPayload = Pick<ClientCreatePayload, 'name' | 'email' | 'domain'>

export function useClients(filters: { q?: string; status?: string }) {
  return useQuery({
    queryKey: ['clients', filters],
    queryFn: async () => {
      const params = new URLSearchParams()
      if (filters.q) params.set('q', filters.q)
      if (filters.status) params.set('status', filters.status)
      return (await request<{ data: Client[] }>(`/clients/?${params}`)).data
    },
  })
}

export function useClient(id: number) {
  return useQuery({
    queryKey: ['client', id],
    queryFn: async () => (await request<{ data: Client }>(`/clients/${id}/`)).data,
  })
}

function useClientMutation<T>(fn: (input: T) => Promise<unknown>) {
  const queryClient = useQueryClient()

  return useMutation({
    mutationFn: fn,
    onSuccess: () => Promise.all([
      queryClient.invalidateQueries({ queryKey: ['clients'] }),
      queryClient.invalidateQueries({ queryKey: ['client'] }),
    ]),
  })
}

export function useCreateClient() {
  return useClientMutation((body: ClientCreatePayload) => request('/clients/', { method: 'POST', body }))
}

export function useEditClient(id: number) {
  return useClientMutation((body: ClientEditPayload) => request(`/clients/${id}/`, { method: 'PATCH', body }))
}

/** Deactivating takes the store offline; nothing is deleted. */
export function useSetClientActive(id: number) {
  return useClientMutation((active: boolean) =>
    active ? request(`/clients/${id}/activate/`, { method: 'POST' }) : request(`/clients/${id}/`, { method: 'DELETE' }),
  )
}

export type AdminPayload = { name?: string; email?: string; status?: 'ACTIVE' | 'INACTIVE' }

/** Rename the client's one admin, change their email, or switch them off. */
export function useUpdateClientAdmin(clientId: number) {
  return useClientMutation((body: AdminPayload) => request(`/clients/${clientId}/admin/`, { method: 'PATCH', body }))
}
