import { Navigate, useLocation, useNavigate } from 'react-router-dom'

import { sendCustomerOtp, verifyCustomerOtp } from '@/api/customerAuth'
import { OtpLoginForm } from '@/components/OtpLoginForm'
import { useCustomer } from '@/lib/customerAuth'

export function CustomerLoginPage() {
  const { customer, signIn } = useCustomer()
  const navigate = useNavigate()
  const location = useLocation()
  const from = (location.state as { from?: string } | null)?.from ?? '/'

  if (customer) return <Navigate to={from} replace />

  return (
    <div className="flex justify-center py-8">
      <OtpLoginForm
        title="Sign in"
        send={sendCustomerOtp}
        verify={async (email, otp) => {
          const { user, access_token, refresh_token } = await verifyCustomerOtp(email, otp)
          signIn({ email: user.email, name: null, phone_number: null }, { access_token, refresh_token })
          navigate(from, { replace: true })
        }}
      />
    </div>
  )
}
