import { useParams, Link } from 'react-router-dom'
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query'
import { ArrowLeft, Truck } from 'lucide-react'
import { apiClient } from '@/lib/api-client'
import { formatPrice, formatDate } from '@/utils'

const STATUS_COLORS: Record<string, string> = {
  pending: 'bg-amber-50 text-amber-700',
  confirmed: 'bg-blue-50 text-blue-700',
  processing: 'bg-blue-50 text-blue-700',
  shipped: 'bg-purple-50 text-purple-700',
  delivered: 'bg-green-50 text-green-700',
  cancelled: 'bg-red-50 text-red-700',
}

interface OrderItem {
  id: string
  product_name: string
  size: string
  color: string
  quantity: number
  unit_price: number
  total_price: number
  image_url: string | null
}

interface ShippingAddress {
  full_name: string
  address_line_1: string
  address_line_2?: string | null
  city: string
  state?: string | null
  postal_code: string
  country: string
}

interface Order {
  id: string
  order_number: string
  status: string
  payment_status: string
  items: OrderItem[]
  subtotal: number
  shipping_amount: number
  tax_amount: number
  discount_amount: number
  total_amount: number
  shipping_address: ShippingAddress
  tracking_number: string | null
  tracking_url: string | null
  notes: string | null
  created_at: string
}

export default function AccountOrderDetail() {
  const { id } = useParams<{ id: string }>()
  const queryClient = useQueryClient()

  const { data: order, isLoading } = useQuery<Order>({
    queryKey: ['orders', id],
    queryFn: async () => {
      const { data } = await apiClient.get(`/api/v1/orders/${id}`)
      return data.data as Order
    },
    enabled: !!id,
  })

  const cancelMutation = useMutation({
    mutationFn: () => apiClient.post(`/api/v1/orders/${id}/cancel`),
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ['orders', id] }),
  })

  if (isLoading) {
    return (
      <div className="space-y-4 animate-pulse">
        <div className="h-6 bg-brand-100 w-1/3 rounded" />
        <div className="h-32 bg-brand-100 rounded" />
      </div>
    )
  }

  if (!order) {
    return (
      <div className="text-center py-16">
        <p className="text-brand-500">Order not found</p>
        <Link to="/account/orders" className="mt-4 inline-block text-sm text-brand-950 underline">
          Back to orders
        </Link>
      </div>
    )
  }

  const canCancel = ['pending', 'confirmed'].includes(order.status)

  return (
    <div>
      <Link to="/account/orders" className="inline-flex items-center gap-1 text-sm text-brand-500 hover:text-brand-950 mb-6">
        <ArrowLeft className="w-4 h-4" /> All orders
      </Link>

      <div className="flex items-start justify-between mb-6">
        <div>
          <h1 className="font-serif text-2xl font-semibold text-brand-950">{order.order_number}</h1>
          <p className="text-xs text-brand-400 mt-1">{formatDate(order.created_at)}</p>
        </div>
        <span className={`text-xs px-3 py-1.5 font-medium ${STATUS_COLORS[order.status] ?? 'bg-brand-50 text-brand-600'}`}>
          {order.status.charAt(0).toUpperCase() + order.status.slice(1)}
        </span>
      </div>

      {order.tracking_number && (
        <div className="bg-brand-50 border border-brand-100 p-4 mb-6 flex items-center gap-3">
          <Truck className="w-5 h-5 text-brand-500 shrink-0" />
          <div>
            <p className="text-sm font-medium text-brand-950">Tracking: {order.tracking_number}</p>
            {order.tracking_url && (
              <a href={order.tracking_url} target="_blank" rel="noopener noreferrer"
                className="text-xs text-brand-500 underline">
                Track package
              </a>
            )}
          </div>
        </div>
      )}

      {/* Items */}
      <div className="border border-brand-100 mb-6">
        <h2 className="font-medium text-brand-950 px-5 py-3 border-b border-brand-100 text-sm">
          Items ({order.items?.length ?? 0})
        </h2>
        <div className="divide-y divide-brand-100">
          {order.items?.map(item => (
            <div key={item.id} className="flex items-center gap-4 p-4">
              <div className="w-16 h-16 bg-brand-50 shrink-0 overflow-hidden">
                {item.image_url && (
                  <img src={item.image_url} alt="" className="w-full h-full object-cover" />
                )}
              </div>
              <div className="flex-1 min-w-0">
                <p className="text-sm font-medium text-brand-950 truncate">{item.product_name}</p>
                <p className="text-xs text-brand-400">{item.size} · {item.color}</p>
                <p className="text-xs text-brand-400">Qty: {item.quantity}</p>
              </div>
              <p className="text-sm font-medium text-brand-950 shrink-0">
                {formatPrice(Number(item.total_price))}
              </p>
            </div>
          ))}
        </div>
      </div>

      {/* Summary */}
      <div className="border border-brand-100 p-5 mb-6">
        <h2 className="font-medium text-brand-950 mb-4 text-sm">Order summary</h2>
        <div className="space-y-2 text-sm">
          <div className="flex justify-between"><span className="text-brand-500">Subtotal</span><span>{formatPrice(Number(order.subtotal))}</span></div>
          <div className="flex justify-between"><span className="text-brand-500">Shipping</span><span>{Number(order.shipping_amount) === 0 ? 'Free' : formatPrice(Number(order.shipping_amount))}</span></div>
          <div className="flex justify-between"><span className="text-brand-500">Tax</span><span>{formatPrice(Number(order.tax_amount))}</span></div>
          <div className="flex justify-between font-medium text-brand-950 border-t border-brand-100 pt-2">
            <span>Total</span><span>{formatPrice(Number(order.total_amount))}</span>
          </div>
        </div>
      </div>

      {/* Address */}
      {order.shipping_address && (
        <div className="border border-brand-100 p-5 mb-6">
          <h2 className="font-medium text-brand-950 mb-2 text-sm">Shipping address</h2>
          <address className="text-sm text-brand-600 not-italic leading-relaxed">
            {order.shipping_address.full_name}<br />
            {order.shipping_address.address_line_1}<br />
            {order.shipping_address.address_line_2 && <>{order.shipping_address.address_line_2}<br /></>}
            {order.shipping_address.city}, {order.shipping_address.state} {order.shipping_address.postal_code}<br />
            {order.shipping_address.country}
          </address>
        </div>
      )}

      {canCancel && (
        <button
          onClick={() => { if (window.confirm('Cancel this order?')) cancelMutation.mutate() }}
          disabled={cancelMutation.isPending}
          className="text-sm text-red-500 hover:text-red-700 underline"
        >
          {cancelMutation.isPending ? 'Cancelling…' : 'Cancel order'}
        </button>
      )}
    </div>
  )
}
