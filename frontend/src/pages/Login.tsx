import { Navigate, useLocation, useNavigate } from 'react-router-dom'

import { sendOtp, verifyOtp } from '@/api/auth'
import { OtpLoginForm } from '@/components/OtpLoginForm'
import { useAuth } from '@/lib/auth'

export function LoginPage() {
  const { admin, signIn } = useAuth()
  const navigate = useNavigate()
  const location = useLocation()

  if (admin) return <Navigate to="/admin/products" replace />

  return (
    <div className="flex min-h-screen items-center justify-center p-4">
      <OtpLoginForm
        title="Market Admin"
        send={sendOtp}
        verify={async (email, otp) => {
          const { admin: signedIn, access_token, refresh_token } = await verifyOtp(email, otp)
          signIn(signedIn, { access_token, refresh_token })
          const from = (location.state as { from?: string } | null)?.from
          navigate(from ?? '/admin/products', { replace: true })
        }}
      />
    </div>
  )
}
