import { useState } from 'react'
import { Link } from 'react-router-dom'
import { useQuery } from '@tanstack/react-query'
import { Search } from 'lucide-react'
import { apiClient } from '@/lib/api-client'
import { formatPrice, formatDateShort, cn } from '@/utils'

interface AdminOrderRow {
  id: string
  order_number: string
  status: string
  total_amount: number
  created_at: string
  shipping_address: { full_name: string } | null
}

const STATUS_BADGES: Record<string, string> = {
  pending: 'bg-amber-50 text-amber-700',
  confirmed: 'bg-blue-50 text-blue-700',
  processing: 'bg-blue-50 text-blue-700',
  shipped: 'bg-purple-50 text-purple-700',
  delivered: 'bg-green-50 text-green-700',
  cancelled: 'bg-red-50 text-red-700',
  returned: 'bg-orange-50 text-orange-700',
  refunded: 'bg-gray-50 text-gray-600',
}

export default function AdminOrders() {
  const [search, setSearch] = useState('')
  const [status, setStatus] = useState('')
  const [page, setPage] = useState(1)

  const { data, isLoading } = useQuery({
    queryKey: ['admin', 'orders', search, status, page],
    queryFn: async () => {
      const params = new URLSearchParams({ page: String(page), limit: '24' })
      if (search) params.set('search', search)
      if (status) params.set('status', status)
      const { data } = await apiClient.get(`/api/v1/admin/orders?${params}`)
      return data.data
    },
  })

  const orders: AdminOrderRow[] = data?.items ?? []
  const pagination = data?.pagination

  return (
    <div>
      <h1 className="font-serif text-2xl font-semibold text-brand-950 mb-6">Orders</h1>

      <div className="flex gap-3 mb-5">
        <div className="relative flex-1 max-w-xs">
          <Search className="absolute left-3 top-1/2 -translate-y-1/2 w-4 h-4 text-brand-300" />
          <input
            type="search"
            placeholder="Order number…"
            value={search}
            onChange={e => { setSearch(e.target.value); setPage(1) }}
            className="input pl-9 text-sm py-2"
          />
        </div>
        <select
          value={status}
          onChange={e => { setStatus(e.target.value); setPage(1) }}
          className="input text-sm py-2 w-36"
        >
          <option value="">All status</option>
          {['pending','confirmed','processing','shipped','delivered','cancelled','returned','refunded'].map(s => (
            <option key={s} value={s}>{s.charAt(0).toUpperCase() + s.slice(1)}</option>
          ))}
        </select>
      </div>

      <div className="bg-white border border-brand-100 overflow-hidden">
        {isLoading ? (
          <div className="p-8 text-center text-brand-400 text-sm">Loading…</div>
        ) : orders.length === 0 ? (
          <div className="p-8 text-center text-brand-400 text-sm">No orders found</div>
        ) : (
          <table className="w-full text-sm">
            <thead className="border-b border-brand-100">
              <tr>
                {['Order', 'Date', 'Customer', 'Total', 'Status', ''].map(h => (
                  <th key={h} className="text-left px-4 py-3 text-xs uppercase tracking-wide text-brand-400 font-medium">{h}</th>
                ))}
              </tr>
            </thead>
            <tbody className="divide-y divide-brand-100">
              {orders.map(o => (
                <tr key={o.id} className="hover:bg-brand-50 transition-colors">
                  <td className="px-4 py-3 font-mono text-xs text-brand-950">{o.order_number}</td>
                  <td className="px-4 py-3 text-brand-500">{formatDateShort(o.created_at)}</td>
                  <td className="px-4 py-3 text-brand-600">{o.shipping_address?.full_name ?? '—'}</td>
                  <td className="px-4 py-3 font-medium text-brand-950">{formatPrice(Number(o.total_amount))}</td>
                  <td className="px-4 py-3">
                    <span className={cn('text-xs px-2 py-0.5 font-medium', STATUS_BADGES[o.status] ?? 'bg-brand-50 text-brand-500')}>
                      {o.status}
                    </span>
                  </td>
                  <td className="px-4 py-3">
                    <Link to={`/admin/orders/${o.id}`} className="text-xs text-brand-600 hover:text-brand-950 underline">View</Link>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        )}
      </div>

      {pagination && pagination.total_pages > 1 && (
        <div className="flex justify-between mt-4 text-sm text-brand-500">
          <span>{pagination.total} total orders</span>
          <div className="flex gap-2">
            <button onClick={() => setPage(p => Math.max(1, p - 1))} disabled={page === 1} className="btn-secondary px-3 py-1.5 text-xs disabled:opacity-40">Previous</button>
            <button onClick={() => setPage(p => p + 1)} disabled={page >= pagination.total_pages} className="btn-secondary px-3 py-1.5 text-xs disabled:opacity-40">Next</button>
          </div>
        </div>
      )}
    </div>
  )
}
