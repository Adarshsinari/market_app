import { request, type Tokens } from '@/lib/api'

export type Admin = { id: number; name: string; email: string; role: 'SUPER_USER' | 'ADMIN' }

export function sendOtp(email: string) {
  return request('/auth/send-otp/', { method: 'POST', body: { email }, auth: false })
}

export function verifyOtp(email: string, otp: string) {
  return request<Tokens & { admin: Admin }>('/auth/verify-otp/', {
    method: 'POST',
    body: { email, otp },
    auth: false,
  })
}

export async function fetchMe() {
  return (await request<{ data: Admin }>('/me/')).data
}

export function requestLogout(refreshToken: string) {
  return request('/auth/logout/', {
    method: 'POST',
    body: { refresh_token: refreshToken },
    auth: false,
  })
}
