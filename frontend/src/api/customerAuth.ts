import { request, type Tokens } from '@/lib/api'

export type CustomerProfile = { name: string | null; phone_number: string | null }

const AUTH = '/api/auth'

export function sendCustomerOtp(email: string) {
  return request('/send-otp/', { base: AUTH, method: 'POST', body: { email }, auth: false })
}

export function verifyCustomerOtp(email: string, otp: string) {
  return request<Tokens & { user: { id: number; email: string } }>('/verify-otp/', {
    base: AUTH,
    method: 'POST',
    body: { email, otp },
    auth: false,
  })
}

export async function fetchProfile() {
  return (await request<{ data: CustomerProfile }>('/me/', { base: '/api/users', session: 'customer' })).data
}

export function customerLogout(refreshToken: string) {
  return request('/logout/', { base: AUTH, method: 'POST', body: { refresh_token: refreshToken }, auth: false })
}

export async function updateProfile(input: { name: string; phone_number: string }) {
  return (
    await request<{ data: CustomerProfile }>('/me/', {
      base: '/api/users',
      session: 'customer',
      method: 'PATCH',
      body: input,
    })
  ).data
}
