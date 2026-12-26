import { keepPreviousData, useMutation, useQuery, useQueryClient } from '@tanstack/react-query'

import { request } from '@/lib/api'
import type { CartLine } from '@/lib/cart'

export type OrderStatus = 'PLACED' | 'CONFIRMED' | 'SHIPPED' | 'DELIVERED' | 'CANCELLED'

export type OrderItem = {
  id: number
  variant_id: number | null
  product_name: string
  sku: string
  options: Record<string, string | number>
  image: string | null
  unit_price: string
  quantity: number
  line_total: string
}

export type Order = {
  number: number
  reference: string
  status: OrderStatus
  payment_method: 'COD'
  payment_status: 'UNPAID' | 'PAID'
  shipping_name: string
  shipping_phone: string
  shipping_address_line1: string
  shipping_address_line2: string
  shipping_city: string
  shipping_state: string
  shipping_pincode: string
  note: string
  subtotal: string
  total: string
  items: OrderItem[]
  paid_at: string | null
  cancelled_at: string | null
  created_at: string
  customer?: { id: number; name: string | null; email: string | null; phone_number: string | null }
}

export type OrderSummary = {
  number: number
  reference: string
  status: OrderStatus
  payment_status: 'UNPAID' | 'PAID'
  total: string
  item_count: number
  thumbnails: string[]
  created_at: string
  customer_email?: string
  shipping_name?: string
}

export type OrderList = { data: OrderSummary[]; count: number }

export type Address = {
  shipping_name: string
  shipping_phone: string
  shipping_address_line1: string
  shipping_address_line2: string
  shipping_city: string
  shipping_state: string
  shipping_pincode: string
}

export type CartItem =
  | { variant_id: number; available: false }
  | {
      variant_id: number
      available: true
      product_name: string
      product_slug: string
      sku: string
      options: Record<string, string | number>
      price: string
      compare_at_price: string | null
      image: string | null
      max_quantity: number
    }

export const STATUS_LABELS: Record<OrderStatus, string> = {
  PLACED: 'Placed',
  CONFIRMED: 'Confirmed',
  SHIPPED: 'Shipped',
  DELIVERED: 'Delivered',
  CANCELLED: 'Cancelled',
}

const customer = { session: 'customer', base: '/api/store' } as const

/** Today's price, stock and availability for the cart's lines. */
export function useCartCheck(lines: CartLine[]) {
  return useQuery({
    queryKey: ['store', 'cart', lines],
    enabled: lines.length > 0,
    queryFn: async () =>
      (await request<{ data: CartItem[] }>('/cart/check/', { base: '/api/store', auth: false, method: 'POST', body: { items: lines } }))
        .data,
    placeholderData: keepPreviousData,
  })
}

export function useMyOrders(offset: number, limit: number) {
  return useQuery({
    queryKey: ['customer', 'orders', offset, limit],
    queryFn: () => request<OrderList>('/orders/', { ...customer, query: { offset, limit } }),
    placeholderData: keepPreviousData,
  })
}

export function useMyOrder(number: number) {
  return useQuery({
    queryKey: ['customer', 'order', number],
    queryFn: async () => (await request<{ data: Order }>(`/orders/${number}/`, customer)).data,
  })
}

export function usePlaceOrder() {
  const queryClient = useQueryClient()

  return useMutation({
    mutationFn: async (body: { items: CartLine[]; note?: string } & Address) =>
      (await request<{ data: Order }>('/orders/', { ...customer, method: 'POST', body })).data,
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ['customer', 'orders'] }),
  })
}

export function useCancelMyOrder(number: number) {
  const queryClient = useQueryClient()

  return useMutation({
    mutationFn: () => request(`/orders/${number}/cancel/`, { ...customer, method: 'POST' }),
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ['customer'] }),
  })
}

// Admin

export type AdminOrderFilters = { status?: string; q?: string; limit: number; offset: number }

export function useAdminOrders(filters: AdminOrderFilters) {
  return useQuery({
    queryKey: ['admin', 'orders', filters],
    queryFn: () => request<OrderList>('/orders/', { query: filters }),
    placeholderData: keepPreviousData,
  })
}

export function useAdminOrder(number: number) {
  return useQuery({
    queryKey: ['admin', 'order', number],
    queryFn: async () => (await request<{ data: Order }>(`/orders/${number}/`)).data,
  })
}

export function useOrderAction(number: number) {
  const queryClient = useQueryClient()

  return useMutation({
    mutationFn: (action: OrderStatus | 'MARK_PAID') =>
      action === 'MARK_PAID'
        ? request(`/orders/${number}/mark-paid/`, { method: 'POST' })
        : request(`/orders/${number}/status/`, { method: 'POST', body: { status: action } }),
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ['admin'] }),
  })
}
