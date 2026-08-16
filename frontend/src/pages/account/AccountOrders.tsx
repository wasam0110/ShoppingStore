import { Link } from 'react-router-dom'
import { useQuery } from '@tanstack/react-query'
import { ChevronRight, Package } from 'lucide-react'
import { apiClient } from '@/lib/api-client'
import { formatPrice, formatDateShort } from '@/utils'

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

export default function AccountOrders() {
  const { data, isLoading } = useQuery({
    queryKey: ['orders'],
    queryFn: async () => {
      const { data } = await apiClient.get('/api/v1/orders?page=1&limit=20')
      return data.data
    },
  })

  const orders = data?.items ?? []

  return (
    <div>
      <h1 className="font-serif text-2xl font-semibold text-brand-950 mb-6">Orders</h1>

      {isLoading ? (
        <div className="space-y-3">
          {[1, 2, 3].map(i => <div key={i} className="h-24 bg-brand-50 animate-pulse" />)}
        </div>
      ) : orders.length === 0 ? (
        <div className="border border-brand-100 p-12 text-center">
          <Package className="w-10 h-10 text-brand-200 mx-auto mb-4" />
          <p className="text-brand-500">No orders yet</p>
          <Link to="/shop" className="mt-3 inline-block btn-primary px-6 py-2.5 text-sm">
            Shop now
          </Link>
        </div>
      ) : (
        <div className="space-y-3">
          {orders.map((order: Record<string, unknown>) => (
            <Link
              key={order.id as string}
              to={`/account/orders/${order.id}`}
              className="block border border-brand-100 p-5 hover:border-brand-300 transition-colors"
            >
              <div className="flex items-start justify-between">
                <div>
                  <p className="font-medium text-brand-950 text-sm">
                    {order.order_number as string}
                  </p>
                  <p className="text-xs text-brand-400 mt-1">
                    {formatDateShort(order.created_at as string)}
                  </p>
                  <p className="text-sm font-medium text-brand-950 mt-2">
                    {formatPrice(Number(order.total_amount))}
                  </p>
                </div>
                <div className="flex items-center gap-3">
                  <span className={`text-xs px-2.5 py-1 font-medium ${STATUS_COLORS[order.status as string] ?? 'bg-brand-50 text-brand-600'}`}>
                    {(order.status as string).charAt(0).toUpperCase() + (order.status as string).slice(1)}
                  </span>
                  <ChevronRight className="w-4 h-4 text-brand-300" />
                </div>
              </div>
              {Array.isArray(order.items) && order.items.length > 0 && (
                <p className="text-xs text-brand-400 mt-2">
                  {order.items.length} item{order.items.length !== 1 ? 's' : ''}
                  {order.items.length > 0 && ` · ${(order.items[0] as Record<string, unknown>).product_name}`}
                  {order.items.length > 1 && ` and ${order.items.length - 1} more`}
                </p>
              )}
            </Link>
          ))}
        </div>
      )}
    </div>
  )
}
