import { lazy, Suspense } from 'react'
import { createBrowserRouter, Navigate, Outlet } from 'react-router-dom'
import { useAuth, useIsAdmin } from '@/context/AuthContext'

// ===========================
// Layouts
// ===========================
import StorefrontLayout from '@/layouts/StorefrontLayout'
import AccountLayout from '@/layouts/AccountLayout'
import AdminLayout from '@/layouts/AdminLayout'

// ===========================
// Eagerly loaded pages
// ===========================
import HomePage from '@/pages/HomePage'
import NotFoundPage from '@/pages/NotFoundPage'

// ===========================
// Lazy loaded storefront pages
// ===========================
const ShopPage = lazy(() => import('@/pages/ShopPage'))
const ProductPage = lazy(() => import('@/pages/ProductPage'))
const CategoryPage = lazy(() => import('@/pages/CategoryPage'))
const CollectionPage = lazy(() => import('@/pages/CollectionPage'))
const SearchPage = lazy(() => import('@/pages/SearchPage'))
const CartPage = lazy(() => import('@/pages/CartPage'))
const CheckoutPage = lazy(() => import('@/pages/checkout/CheckoutPage'))
const CheckoutSuccessPage = lazy(() => import('@/pages/checkout/CheckoutSuccessPage'))
const CheckoutFailedPage = lazy(() => import('@/pages/checkout/CheckoutFailedPage'))

// ===========================
// Lazy loaded auth pages
// ===========================
const LoginPage = lazy(() => import('@/pages/auth/LoginPage'))
const RegisterPage = lazy(() => import('@/pages/auth/RegisterPage'))
const ForgotPasswordPage = lazy(() => import('@/pages/auth/ForgotPasswordPage'))
const ResetPasswordPage = lazy(() => import('@/pages/auth/ResetPasswordPage'))
const VerifyEmailPage = lazy(() => import('@/pages/auth/VerifyEmailPage'))
const AuthCallbackPage = lazy(() => import('@/pages/auth/AuthCallbackPage'))

// ===========================
// Lazy loaded account pages
// ===========================
const AccountDashboard = lazy(() => import('@/pages/account/AccountDashboard'))
const AccountOrders = lazy(() => import('@/pages/account/AccountOrders'))
const AccountOrderDetail = lazy(() => import('@/pages/account/AccountOrderDetail'))
const AccountWishlist = lazy(() => import('@/pages/account/AccountWishlist'))
const AccountAddresses = lazy(() => import('@/pages/account/AccountAddresses'))
const AccountProfile = lazy(() => import('@/pages/account/AccountProfile'))
const AccountSecurity = lazy(() => import('@/pages/account/AccountSecurity'))
const AccountNotifications = lazy(() => import('@/pages/account/AccountNotifications'))

// ===========================
// Lazy loaded static pages
// ===========================
const AboutPage = lazy(() => import('@/pages/AboutPage'))
const ContactPage = lazy(() => import('@/pages/ContactPage'))
const FaqPage = lazy(() => import('@/pages/FaqPage'))
const SizeGuidePage = lazy(() => import('@/pages/SizeGuidePage'))
const PrivacyPage = lazy(() => import('@/pages/PrivacyPage'))
const TermsPage = lazy(() => import('@/pages/TermsPage'))
const ShippingPage = lazy(() => import('@/pages/ShippingPage'))
const ReturnsPage = lazy(() => import('@/pages/ReturnsPage'))

// ===========================
// Lazy loaded admin pages
// ===========================
const AdminDashboard = lazy(() => import('@/pages/admin/AdminDashboard'))
const AdminProducts = lazy(() => import('@/pages/admin/AdminProducts'))
const AdminProductForm = lazy(() => import('@/pages/admin/AdminProductForm'))
const AdminInventory = lazy(() => import('@/pages/admin/AdminInventory'))
const AdminOrders = lazy(() => import('@/pages/admin/AdminOrders'))
const AdminOrderDetail = lazy(() => import('@/pages/admin/AdminOrderDetail'))
const AdminCustomers = lazy(() => import('@/pages/admin/AdminCustomers'))
const AdminCategories = lazy(() => import('@/pages/admin/AdminCategories'))
const AdminCollections = lazy(() => import('@/pages/admin/AdminCollections'))
const AdminReviews = lazy(() => import('@/pages/admin/AdminReviews'))
const AdminCoupons = lazy(() => import('@/pages/admin/AdminCoupons'))
const AdminContent = lazy(() => import('@/pages/admin/AdminContent'))
const AdminAnalytics = lazy(() => import('@/pages/admin/AdminAnalytics'))
const AdminSettings = lazy(() => import('@/pages/admin/AdminSettings'))
const AdminAuditLogs = lazy(() => import('@/pages/admin/AdminAuditLogs'))

// ===========================
// Route Guards
// ===========================

function RequireAuth({ children }: { children: React.ReactNode }) {
  const { isAuthenticated, isLoading } = useAuth()

  if (isLoading) {
    return (
      <div className="flex items-center justify-center min-h-screen">
        <div className="w-6 h-6 border-2 border-brand-950 border-t-transparent rounded-full animate-spin" />
      </div>
    )
  }

  if (!isAuthenticated) {
    return <Navigate to="/login" replace />
  }

  return <>{children}</>
}

function RequireAdmin({ children }: { children: React.ReactNode }) {
  const { isAuthenticated, isLoading } = useAuth()
  const isAdmin = useIsAdmin()

  if (isLoading) {
    return (
      <div className="flex items-center justify-center min-h-screen">
        <div className="w-6 h-6 border-2 border-brand-950 border-t-transparent rounded-full animate-spin" />
      </div>
    )
  }

  if (!isAuthenticated) {
    return <Navigate to="/login" replace />
  }

  if (!isAdmin) {
    return <Navigate to="/" replace />
  }

  return <>{children}</>
}

function RedirectIfAuthenticated({ children }: { children: React.ReactNode }) {
  const { isAuthenticated, isLoading } = useAuth()

  if (isLoading) return null

  if (isAuthenticated) {
    return <Navigate to="/account" replace />
  }

  return <>{children}</>
}

// ===========================
// Page loader
// ===========================

function PageLoader() {
  return (
    <div className="flex items-center justify-center min-h-[60vh]">
      <div className="w-6 h-6 border-2 border-brand-950 border-t-transparent rounded-full animate-spin" />
    </div>
  )
}

function SuspenseOutlet() {
  return (
    <Suspense fallback={<PageLoader />}>
      <Outlet />
    </Suspense>
  )
}

// ===========================
// Router
// ===========================

export const router = createBrowserRouter([
  // ===========================
  // Storefront
  // ===========================
  {
    path: '/',
    element: <StorefrontLayout />,
    children: [
      {
        element: <SuspenseOutlet />,
        children: [
          { index: true, element: <HomePage /> },
          { path: 'shop', element: <ShopPage /> },
          { path: 'products/:slug', element: <ProductPage /> },
          { path: 'categories/:slug', element: <CategoryPage /> },
          { path: 'collections/:slug', element: <CollectionPage /> },
          { path: 'search', element: <SearchPage /> },
          { path: 'cart', element: <CartPage /> },
          { path: 'about', element: <AboutPage /> },
          { path: 'contact', element: <ContactPage /> },
          { path: 'faq', element: <FaqPage /> },
          { path: 'size-guide', element: <SizeGuidePage /> },
          { path: 'privacy', element: <PrivacyPage /> },
          { path: 'terms', element: <TermsPage /> },
          { path: 'shipping', element: <ShippingPage /> },
          { path: 'returns', element: <ReturnsPage /> },
        ],
      },

      // Checkout (requires auth)
      {
        path: 'checkout',
        element: (
          <RequireAuth>
            <SuspenseOutlet />
          </RequireAuth>
        ),
        children: [
          { index: true, element: <CheckoutPage /> },
          { path: 'success', element: <CheckoutSuccessPage /> },
          { path: 'failed', element: <CheckoutFailedPage /> },
        ],
      },

      // Account (requires auth)
      {
        path: 'account',
        element: (
          <RequireAuth>
            <AccountLayout />
          </RequireAuth>
        ),
        children: [
          {
            element: <SuspenseOutlet />,
            children: [
              { index: true, element: <AccountDashboard /> },
              { path: 'orders', element: <AccountOrders /> },
              { path: 'orders/:id', element: <AccountOrderDetail /> },
              { path: 'wishlist', element: <AccountWishlist /> },
              { path: 'addresses', element: <AccountAddresses /> },
              { path: 'profile', element: <AccountProfile /> },
              { path: 'security', element: <AccountSecurity /> },
              { path: 'notifications', element: <AccountNotifications /> },
            ],
          },
        ],
      },
    ],
  },

  // ===========================
  // Auth pages (standalone — no storefront layout)
  // ===========================
  {
    element: (
      <Suspense fallback={<PageLoader />}>
        <Outlet />
      </Suspense>
    ),
    children: [
      {
        path: 'login',
        element: (
          <RedirectIfAuthenticated>
            <LoginPage />
          </RedirectIfAuthenticated>
        ),
      },
      {
        path: 'register',
        element: (
          <RedirectIfAuthenticated>
            <RegisterPage />
          </RedirectIfAuthenticated>
        ),
      },
      { path: 'verify-email', element: <VerifyEmailPage /> },
      { path: 'forgot-password', element: <ForgotPasswordPage /> },
      { path: 'reset-password', element: <ResetPasswordPage /> },
      { path: 'auth/callback', element: <AuthCallbackPage /> },
    ],
  },

  // ===========================
  // Admin
  // ===========================
  {
    path: 'admin',
    element: (
      <RequireAdmin>
        <AdminLayout />
      </RequireAdmin>
    ),
    children: [
      {
        element: <SuspenseOutlet />,
        children: [
          { index: true, element: <AdminDashboard /> },
          { path: 'products', element: <AdminProducts /> },
          { path: 'products/new', element: <AdminProductForm /> },
          { path: 'products/:id', element: <AdminProductForm /> },
          { path: 'inventory', element: <AdminInventory /> },
          { path: 'orders', element: <AdminOrders /> },
          { path: 'orders/:id', element: <AdminOrderDetail /> },
          { path: 'customers', element: <AdminCustomers /> },
          { path: 'categories', element: <AdminCategories /> },
          { path: 'collections', element: <AdminCollections /> },
          { path: 'reviews', element: <AdminReviews /> },
          { path: 'coupons', element: <AdminCoupons /> },
          { path: 'content', element: <AdminContent /> },
          { path: 'analytics', element: <AdminAnalytics /> },
          { path: 'settings', element: <AdminSettings /> },
          { path: 'audit-logs', element: <AdminAuditLogs /> },
        ],
      },
    ],
  },

  // ===========================
  // 404
  // ===========================
  { path: '*', element: <NotFoundPage /> },
])
