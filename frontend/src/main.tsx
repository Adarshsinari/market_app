import { MutationCache, QueryClient, QueryClientProvider } from '@tanstack/react-query'
import { StrictMode } from 'react'
import { createRoot } from 'react-dom/client'
import { BrowserRouter } from 'react-router-dom'

import App from './App.tsx'
import { CartProvider } from './lib/cart.tsx'
import { CustomerAuthProvider } from './lib/customerAuth.tsx'
import { showToast } from './lib/toast.ts'
import './index.css'

// Every change saved in the admin portal shows a toast: the server's own message, or "Saved.".
const queryClient = new QueryClient({
  mutationCache: new MutationCache({
    onSuccess: (data) => {
      const path = window.location.pathname

      if (!path.startsWith('/admin') || path.startsWith('/admin/login')) return

      const message = (data as { message?: unknown } | undefined)?.message
      showToast(typeof message === 'string' && message ? message : 'Saved.')
    },
  }),
  defaultOptions: { queries: { retry: false, refetchOnWindowFocus: false } },
})

createRoot(document.getElementById('root')!).render(
  <StrictMode>
    <QueryClientProvider client={queryClient}>
      <BrowserRouter>
        <CustomerAuthProvider>
          <CartProvider>
            <App />
          </CartProvider>
        </CustomerAuthProvider>
      </BrowserRouter>
    </QueryClientProvider>
  </StrictMode>,
)
