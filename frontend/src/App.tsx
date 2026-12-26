import { lazy, Suspense } from 'react'
import { Link, Navigate, Route, Routes } from 'react-router-dom'

import { StoreShell } from '@/components/store/StoreShell'
import { AdminAuthLayout, RequireAuth } from '@/lib/auth'
import { RequireCustomer } from '@/lib/customerAuth'
import { AddressesPage } from '@/pages/store/Addresses'
import { CartPage } from '@/pages/store/Cart'
import { CheckoutPage } from '@/pages/store/Checkout'
import { CustomerLoginPage } from '@/pages/store/CustomerLogin'
import { OrderDetailPage, OrdersPage } from '@/pages/store/Orders'
import { ProfilePage } from '@/pages/store/Profile'
import { CatalogPage } from '@/pages/store/Catalog'
import { ProductDetailPage } from '@/pages/store/ProductDetail'

// The admin portal is loaded only when someone opens it, so shoppers do not download it.
const AppShell = lazy(() => import('@/components/AppShell').then((m) => ({ default: m.AppShell })))
const LoginPage = lazy(() => import('@/pages/Login').then((m) => ({ default: m.LoginPage })))
const CategoriesPage = lazy(() => import('@/pages/Categories').then((m) => ({ default: m.CategoriesPage })))
const ProductsPage = lazy(() => import('@/pages/Products').then((m) => ({ default: m.ProductsPage })))
const ProductCreatePage = lazy(() => import('@/pages/ProductForm').then((m) => ({ default: m.ProductCreatePage })))
const AdminOrdersPage = lazy(() => import('@/pages/AdminOrders').then((m) => ({ default: m.AdminOrdersPage })))
const AdminOrderDetailPage = lazy(() => import('@/pages/AdminOrders').then((m) => ({ default: m.AdminOrderDetailPage })))
const ProductEditPage = lazy(() => import('@/pages/ProductForm').then((m) => ({ default: m.ProductEditPage })))

function NotFound() {
  return (
    <div className="rounded-lg bg-white p-8 text-center">
      <p className="font-medium">Page not found.</p>
      <Link to="/" className="text-sm underline">
        Back to the store
      </Link>
    </div>
  )
}

export default function App() {
  return (
    <Suspense fallback={<p className="p-8 text-sm text-slate-500">Loading…</p>}>
      <Routes>
      <Route element={<StoreShell />}>
        <Route path="/" element={<CatalogPage />} />
        <Route path="/c/:slug" element={<CatalogPage />} />
        <Route path="/p/:slug" element={<ProductDetailPage />} />
        <Route path="/cart" element={<CartPage />} />
        <Route path="/login" element={<CustomerLoginPage />} />
        <Route path="/checkout" element={<RequireCustomer><CheckoutPage /></RequireCustomer>} />
        <Route path="/account/profile" element={<RequireCustomer><ProfilePage /></RequireCustomer>} />
        <Route path="/account/addresses" element={<RequireCustomer><AddressesPage /></RequireCustomer>} />
        <Route path="/orders" element={<RequireCustomer><OrdersPage /></RequireCustomer>} />
        <Route path="/orders/:number" element={<RequireCustomer><OrderDetailPage /></RequireCustomer>} />
        <Route path="*" element={<NotFound />} />
      </Route>

      <Route element={<AdminAuthLayout />}>
      <Route path="/admin/login" element={<LoginPage />} />
      <Route
        path="/admin"
        element={
          <RequireAuth>
            <AppShell />
          </RequireAuth>
        }
      >
        <Route index element={<Navigate to="products" replace />} />
        <Route path="products" element={<ProductsPage />} />
        <Route path="products/new" element={<ProductCreatePage />} />
        <Route path="products/:id" element={<ProductEditPage />} />
        <Route path="categories" element={<CategoriesPage />} />
        <Route path="orders" element={<AdminOrdersPage />} />
        <Route path="orders/:number" element={<AdminOrderDetailPage />} />
      </Route>
      </Route>
      </Routes>
    </Suspense>
  )
}
