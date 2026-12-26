import { keepPreviousData, useQuery } from '@tanstack/react-query'

import { request } from '@/lib/api'
import type { SavedAddress } from './addresses'
import type { OrderSummary } from './orders'

export type Customer = {
  id: number
  name: string | null
  email: string | null
  phone_number: string | null
  status: 'ACTIVE' | 'INACTIVE'
  created_at: string
  last_login_at: string | null
  orders: number
  spent: string
}

export type CustomerDetail = Customer & { addresses: SavedAddress[]; recent_orders: OrderSummary[] }

export type CustomerFilters = { q?: string; status?: string; limit: number; offset: number }

export function useCustomers(filters: CustomerFilters) {
  return useQuery({
    queryKey: ['admin', 'customers', filters],
    queryFn: () => request<{ data: Customer[]; count: number }>('/customers/', { query: filters }),
    placeholderData: keepPreviousData,
  })
}

export function useCustomerDetail(id: number) {
  return useQuery({
    queryKey: ['admin', 'customer', id],
    queryFn: async () => (await request<{ data: CustomerDetail }>(`/customers/${id}/`)).data,
  })
}
