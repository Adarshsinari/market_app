import { useQuery } from '@tanstack/react-query'

import { request } from '@/lib/api'
import type { OrderStatus } from './orders'

export type AdminDashboard = {
  role: 'ADMIN'
  products: number
  customers: number
  low_stock: number
  low_stock_limit: number
  orders: Record<OrderStatus, number>
  orders_total: number
  sales: string
  recent_orders: { number: number; name: string; total: string; status: OrderStatus; created_at: string }[]
}

export type SuperDashboard = {
  role: 'SUPER_USER'
  clients: { active: number; inactive: number }
  products: number
  orders: number
  customers: number
  recent_clients: { id: number; name: string; domain: string; status: string; created_at: string }[]
}

export function useDashboard() {
  return useQuery({
    queryKey: ['dashboard'],
    queryFn: async () => (await request<{ data: AdminDashboard | SuperDashboard }>('/dashboard/')).data,
  })
}
