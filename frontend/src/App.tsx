import { lazy, Suspense } from 'react'
import { Link, Navigate, Route, Routes } from 'react-router-dom'

import { StoreShell } from '@/components/store/StoreShell'
import { RequireAuth } from '@/lib/auth'
import { CatalogPage } from '@/pages/store/Catalog'
import { ProductDetailPage } from '@/pages/store/ProductDetail'

// The admin portal is loaded only when someone opens it, so shoppers do not download it.
const AppShell = lazy(() => import('@/components/AppShell').then((m) => ({ default: m.AppShell })))
const LoginPage = lazy(() => import('@/pages/Login').then((m) => ({ default: m.LoginPage })))
const CategoriesPage = lazy(() => import('@/pages/Categories').then((m) => ({ default: m.CategoriesPage })))
const ProductsPage = lazy(() => import('@/pages/Products').then((m) => ({ default: m.ProductsPage })))
const ProductCreatePage = lazy(() => import('@/pages/ProductForm').then((m) => ({ default: m.ProductCreatePage })))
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
        <Route path="*" element={<NotFound />} />
      </Route>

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
      </Route>
      </Routes>
    </Suspense>
  )
}
