/**
 * Account dashboard — order summary, quick links, profile overview.
 */

import { Link } from 'react-router-dom'
import { Package, Heart, MapPin, Bell, ChevronRight, ShoppingBag } from 'lucide-react'
import { useAuth } from '@/context/AuthContext'
import { useQuery } from '@tanstack/react-query'
import { apiClient } from '@/lib/api-client'
import { formatPrice, formatDateShort } from '@/utils'

function useRecentOrders() {
  return useQuery({
    queryKey: ['orders', 'recent'],
    queryFn: async () => {
      const { data } = await apiClient.get('/api/v1/orders?page=1&limit=3')
      return data.data?.items ?? []
    },
  })
}

const STATUS_COLORS: Record<string, string> = {
  pending: 'bg-amber-50 text-amber-700',
  confirmed: 'bg-blue-50 text-blue-700',
  processing: 'bg-blue-50 text-blue-700',
  shipped: 'bg-purple-50 text-purple-700',
  delivered: 'bg-green-50 text-green-700',
  cancelled: 'bg-red-50 text-red-700',
  returned: 'bg-orange-50 text-orange-700',
  refunded: 'bg-gray-50 text-gray-600',
}

const quickLinks = [
  { label: 'Orders', to: '/account/orders', icon: Package, desc: 'Track & manage orders' },
  { label: 'Wishlist', to: '/account/wishlist', icon: Heart, desc: 'Saved items' },
  { label: 'Addresses', to: '/account/addresses', icon: MapPin, desc: 'Shipping addresses' },
  { label: 'Notifications', to: '/account/notifications', icon: Bell, desc: 'Alerts & updates' },
]

export default function AccountDashboard() {
  const { profile } = useAuth()
  const { data: orders = [], isLoading } = useRecentOrders()

  const firstName = profile?.full_name?.split(' ')[0] ?? 'there'

  return (
    <div className="space-y-8">
      {/* Welcome */}
      <div>
        <h1 className="font-serif text-3xl font-semibold text-brand-950">
          Hello, {firstName}
        </h1>
        <p className="text-brand-500 mt-1 text-sm">{profile?.email}</p>
      </div>

      {/* Quick links */}
      <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
        {quickLinks.map(({ label, to, icon: Icon, desc }) => (
          <Link
            key={to}
            to={to}
            className="border border-brand-200 p-5 hover:border-brand-950 transition-colors group"
          >
            <Icon className="w-5 h-5 text-brand-400 group-hover:text-brand-950 transition-colors mb-3" />
            <p className="text-sm font-medium text-brand-950">{label}</p>
            <p className="text-xs text-brand-400 mt-0.5">{desc}</p>
          </Link>
        ))}
      </div>

      {/* Recent Orders */}
      <div>
        <div className="flex items-center justify-between mb-4">
          <h2 className="font-medium text-brand-950">Recent Orders</h2>
          <Link
            to="/account/orders"
            className="text-xs text-brand-500 hover:text-brand-950 flex items-center gap-1"
          >
            View all <ChevronRight className="w-3 h-3" />
          </Link>
        </div>

        {isLoading ? (
          <div className="space-y-3">
            {[1, 2].map(i => (
              <div key={i} className="h-20 bg-brand-50 animate-pulse" />
            ))}
          </div>
        ) : orders.length === 0 ? (
          <div className="border border-brand-100 p-8 text-center">
            <ShoppingBag className="w-8 h-8 text-brand-200 mx-auto mb-3" />
            <p className="text-sm text-brand-400">No orders yet</p>
            <Link
              to="/shop"
              className="mt-3 inline-block text-xs text-brand-950 font-medium underline"
            >
              Start shopping
            </Link>
          </div>
        ) : (
          <div className="space-y-3">
            {orders.map((order: Record<string, unknown>) => (
              <Link
                key={order.id as string}
                to={`/account/orders/${order.id}`}
                className="flex items-center justify-between p-4 border border-brand-100 hover:border-brand-300 transition-colors"
              >
                <div>
                  <p className="text-sm font-medium text-brand-950">
                    {order.order_number as string}
                  </p>
                  <p className="text-xs text-brand-400 mt-0.5">
                    {formatDateShort(order.created_at as string)} ·{' '}
                    {formatPrice(order.total_amount as number)}
                  </p>
                </div>
                <div className="flex items-center gap-3">
                  <span
                    className={`text-xs px-2.5 py-1 font-medium ${
                      STATUS_COLORS[order.status as string] ?? 'bg-brand-50 text-brand-600'
                    }`}
                  >
                    {(order.status as string).charAt(0).toUpperCase() +
                      (order.status as string).slice(1)}
                  </span>
                  <ChevronRight className="w-4 h-4 text-brand-300" />
                </div>
              </Link>
            ))}
          </div>
        )}
      </div>
    </div>
  )
}
