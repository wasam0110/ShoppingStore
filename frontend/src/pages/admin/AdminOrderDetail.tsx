import { useParams, Link } from 'react-router-dom'
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query'
import { ArrowLeft } from 'lucide-react'
import { apiClient } from '@/lib/api-client'
import { formatPrice, formatDate } from '@/utils'

interface AdminOrderItem {
  id: string
  product_name: string
  size: string
  color: string
  quantity: number
  total_price: number
  image_url: string | null
}

interface AdminOrder {
  id: string
  order_number: string
  status: string
  payment_status: string
  items: AdminOrderItem[]
  subtotal: number
  shipping_amount: number
  tax_amount: number
  total_amount: number
  shipping_address: {
    full_name: string
    address_line_1: string
    city: string
    state?: string | null
    postal_code: string
    country: string
  } | null
  created_at: string
}

export default function AdminOrderDetail() {
  const { id } = useParams<{ id: string }>()
  const qc = useQueryClient()

  const { data: order, isLoading } = useQuery<AdminOrder>({
    queryKey: ['admin', 'orders', id],
    queryFn: async () => {
      const { data } = await apiClient.get(`/api/v1/admin/orders/${id}`)
      return data.data as AdminOrder
    },
    enabled: !!id,
  })

  const statusMutation = useMutation({
    mutationFn: (status: string) =>
      apiClient.patch(`/api/v1/admin/orders/${id}/status`, { status }),
    onSuccess: () => qc.invalidateQueries({ queryKey: ['admin', 'orders', id] }),
  })

  if (isLoading) return <div className="animate-pulse h-64 bg-brand-100" />
  if (!order) return <div className="text-brand-400 text-sm">Order not found</div>

  const statuses = ['pending','confirmed','processing','shipped','delivered','cancelled']

  return (
    <div>
      <Link to="/admin/orders" className="inline-flex items-center gap-1 text-sm text-brand-500 hover:text-brand-950 mb-6">
        <ArrowLeft className="w-4 h-4" /> All orders
      </Link>

      <div className="flex items-center justify-between mb-6">
        <div>
          <h1 className="font-serif text-2xl font-semibold text-brand-950">{order.order_number}</h1>
          <p className="text-xs text-brand-400 mt-1">{formatDate(order.created_at)}</p>
        </div>
        <select
          value={order.status}
          onChange={e => statusMutation.mutate(e.target.value)}
          className="input text-sm py-2 w-40"
          disabled={statusMutation.isPending}
        >
          {statuses.map(s => (
            <option key={s} value={s}>{s.charAt(0).toUpperCase() + s.slice(1)}</option>
          ))}
        </select>
      </div>

      <div className="grid md:grid-cols-2 gap-6">
        <div className="bg-white border border-brand-100 p-5">
          <h2 className="font-medium text-brand-950 mb-4 text-sm">Items</h2>
          <div className="space-y-3">
            {order.items?.map(item => (
              <div key={item.id} className="flex items-center gap-3">
                <div className="w-12 h-12 bg-brand-50 shrink-0">
                  {item.image_url && <img src={item.image_url} alt="" className="w-full h-full object-cover" />}
                </div>
                <div className="flex-1 min-w-0">
                  <p className="text-sm font-medium text-brand-950 truncate">{item.product_name}</p>
                  <p className="text-xs text-brand-400">{item.size} · {item.color} · Qty {item.quantity}</p>
                </div>
                <p className="text-sm font-medium shrink-0">{formatPrice(Number(item.total_price))}</p>
              </div>
            ))}
          </div>
          <div className="border-t border-brand-100 mt-4 pt-4 space-y-1 text-sm">
            <div className="flex justify-between text-brand-500"><span>Subtotal</span><span>{formatPrice(Number(order.subtotal))}</span></div>
            <div className="flex justify-between text-brand-500"><span>Shipping</span><span>{formatPrice(Number(order.shipping_amount))}</span></div>
            <div className="flex justify-between text-brand-500"><span>Tax</span><span>{formatPrice(Number(order.tax_amount))}</span></div>
            <div className="flex justify-between font-medium text-brand-950 border-t border-brand-100 pt-1">
              <span>Total</span><span>{formatPrice(Number(order.total_amount))}</span>
            </div>
          </div>
        </div>

        <div className="space-y-4">
          <div className="bg-white border border-brand-100 p-5">
            <h2 className="font-medium text-brand-950 mb-3 text-sm">Payment status</h2>
            <p className="text-sm text-brand-700 capitalize">{order.payment_status}</p>
          </div>
          {order.shipping_address && (
            <div className="bg-white border border-brand-100 p-5">
              <h2 className="font-medium text-brand-950 mb-3 text-sm">Shipping address</h2>
              <address className="text-sm text-brand-600 not-italic leading-relaxed">
                {order.shipping_address.full_name}<br />
                {order.shipping_address.address_line_1}<br />
                {order.shipping_address.city}, {order.shipping_address.state} {order.shipping_address.postal_code}<br />
                {order.shipping_address.country}
              </address>
            </div>
          )}
        </div>
      </div>
    </div>
  )
}
