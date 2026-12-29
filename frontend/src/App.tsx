import { lazy, Suspense } from 'react'
import { Link, Navigate, Route, Routes } from 'react-router-dom'

import { StoreShell } from '@/components/store/StoreShell'
import { AdminAuthLayout, AdminHome, RequireAuth, RequireRole } from '@/lib/auth'
import { RequireCustomer } from '@/lib/customerAuth'
import { AddressesPage } from '@/pages/store/Addresses'
import { CartPage } from '@/pages/store/Cart'
import { CheckoutPage } from '@/pages/store/Checkout'
import { CustomerLoginPage } from '@/pages/store/CustomerLogin'
import { OrderDetailPage, OrdersPage } from '@/pages/store/Orders'
import { PolicyPage } from '@/pages/store/Policy'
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
const DashboardPage = lazy(() => import('@/pages/Dashboard').then((m) => ({ default: m.DashboardPage })))
const CustomersPage = lazy(() => import('@/pages/Customers').then((m) => ({ default: m.CustomersPage })))
const CustomerDetailPage = lazy(() => import('@/pages/CustomerDetail').then((m) => ({ default: m.CustomerDetailPage })))
const BannersPage = lazy(() => import('@/pages/Banners').then((m) => ({ default: m.BannersPage })))
const BestsellersPage = lazy(() => import('@/pages/Bestsellers').then((m) => ({ default: m.BestsellersPage })))
const ThemePage = lazy(() => import('@/pages/Theme').then((m) => ({ default: m.ThemePage })))
const HomeSectionCategoriesPage = lazy(() => import('@/pages/HomeSectionCategories').then((m) => ({ default: m.HomeSectionCategoriesPage })))
const HomeSectionLatestPage = lazy(() => import('@/pages/HomeSectionLatest').then((m) => ({ default: m.HomeSectionLatestPage })))
const HomeSectionCustomPage = lazy(() => import('@/pages/HomeSectionCustom').then((m) => ({ default: m.HomeSectionCustomPage })))
const ReviewsPage = lazy(() => import('@/pages/Reviews').then((m) => ({ default: m.ReviewsPage })))
const PoliciesPage = lazy(() => import('@/pages/Policies').then((m) => ({ default: m.PoliciesPage })))
const ClientsPage = lazy(() => import('@/pages/Clients').then((m) => ({ default: m.ClientsPage })))
const ClientDetailPage = lazy(() => import('@/pages/ClientDetail').then((m) => ({ default: m.ClientDetailPage })))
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
        <Route path="/policies/:slug" element={<PolicyPage />} />
        <Route path="/products" element={<CatalogPage />} />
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
        <Route index element={<AdminHome />} />
        <Route path="dashboard" element={<DashboardPage />} />
        <Route path="clients" element={<RequireRole role="SUPER_USER"><ClientsPage /></RequireRole>} />
        <Route path="clients/:id" element={<RequireRole role="SUPER_USER"><ClientDetailPage /></RequireRole>} />
        <Route path="products" element={<RequireRole role="ADMIN"><ProductsPage /></RequireRole>} />
        <Route path="products/new" element={<RequireRole role="ADMIN"><ProductCreatePage /></RequireRole>} />
        <Route path="products/:id" element={<RequireRole role="ADMIN"><ProductEditPage /></RequireRole>} />
        <Route path="categories" element={<RequireRole role="ADMIN"><CategoriesPage /></RequireRole>} />
        <Route path="slider" element={<RequireRole role="ADMIN"><BannersPage /></RequireRole>} />
        <Route path="colours-logo" element={<RequireRole role="ADMIN"><ThemePage /></RequireRole>} />
        <Route path="category-tiles" element={<RequireRole role="ADMIN"><HomeSectionCategoriesPage /></RequireRole>} />
        <Route path="best-sellers" element={<RequireRole role="ADMIN"><BestsellersPage /></RequireRole>} />
        <Route path="new-arrivals" element={<RequireRole role="ADMIN"><HomeSectionLatestPage /></RequireRole>} />
        <Route path="spotlight" element={<RequireRole role="ADMIN"><HomeSectionCustomPage /></RequireRole>} />
        {/* The old addresses of these pages, so bookmarks keep working. */}
        <Route path="banners" element={<Navigate to="/admin/slider" replace />} />
        <Route path="theme" element={<Navigate to="/admin/colours-logo" replace />} />
        <Route path="bestsellers" element={<Navigate to="/admin/best-sellers" replace />} />
        <Route path="latest" element={<Navigate to="/admin/new-arrivals" replace />} />
        <Route path="custom-section" element={<Navigate to="/admin/spotlight" replace />} />
        <Route path="reviews" element={<RequireRole role="ADMIN"><ReviewsPage /></RequireRole>} />
        <Route path="policies" element={<RequireRole role="ADMIN"><PoliciesPage /></RequireRole>} />
        <Route path="customers" element={<RequireRole role="ADMIN"><CustomersPage /></RequireRole>} />
        <Route path="customers/:id" element={<RequireRole role="ADMIN"><CustomerDetailPage /></RequireRole>} />
        <Route path="orders" element={<RequireRole role="ADMIN"><AdminOrdersPage /></RequireRole>} />
        <Route path="orders/:number" element={<RequireRole role="ADMIN"><AdminOrderDetailPage /></RequireRole>} />
      </Route>
      </Route>
      </Routes>
    </Suspense>
  )
}
