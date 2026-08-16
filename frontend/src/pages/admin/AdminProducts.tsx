import { useState } from 'react'
import { Link } from 'react-router-dom'
import { useQuery } from '@tanstack/react-query'
import { Plus, Search } from 'lucide-react'
import { apiClient } from '@/lib/api-client'
import { formatPrice, cn } from '@/utils'

interface AdminProduct {
  id: string
  name: string
  slug: string
  sku: string
  price: number
  status: string
  images: Array<{ url: string; is_primary: boolean }>
}

const STATUS_BADGES: Record<string, string> = {
  published: 'bg-green-50 text-green-700',
  draft: 'bg-brand-50 text-brand-600',
  archived: 'bg-gray-50 text-gray-500',
}

export default function AdminProducts() {
  const [search, setSearch] = useState('')
  const [status, setStatus] = useState('')
  const [page, setPage] = useState(1)

  const { data, isLoading } = useQuery({
    queryKey: ['admin', 'products', search, status, page],
    queryFn: async () => {
      const params = new URLSearchParams({ page: String(page), limit: '24' })
      if (search) params.set('search', search)
      if (status) params.set('status', status)
      const { data } = await apiClient.get(`/api/v1/admin/products?${params}`)
      return data.data
    },
  })

  const products: AdminProduct[] = data?.items ?? []
  const pagination = data?.pagination

  return (
    <div>
      <div className="flex items-center justify-between mb-6">
        <h1 className="font-serif text-2xl font-semibold text-brand-950">Products</h1>
        <Link to="/admin/products/new" className="btn-primary px-4 py-2 text-sm flex items-center gap-2">
          <Plus className="w-4 h-4" /> New product
        </Link>
      </div>

      <div className="flex gap-3 mb-5">
        <div className="relative flex-1 max-w-xs">
          <Search className="absolute left-3 top-1/2 -translate-y-1/2 w-4 h-4 text-brand-300" />
          <input
            type="search"
            placeholder="Search products…"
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
          <option value="draft">Draft</option>
          <option value="published">Published</option>
          <option value="archived">Archived</option>
        </select>
      </div>

      <div className="bg-white border border-brand-100 overflow-hidden">
        {isLoading ? (
          <div className="p-8 text-center text-brand-400 text-sm">Loading…</div>
        ) : products.length === 0 ? (
          <div className="p-8 text-center text-brand-400 text-sm">No products found</div>
        ) : (
          <table className="w-full text-sm">
            <thead className="border-b border-brand-100">
              <tr>
                {['Product', 'SKU', 'Price', 'Status', ''].map(h => (
                  <th key={h} className="text-left px-4 py-3 text-xs uppercase tracking-wide text-brand-400 font-medium">{h}</th>
                ))}
              </tr>
            </thead>
            <tbody className="divide-y divide-brand-100">
              {products.map(p => (
                <tr key={p.id} className="hover:bg-brand-50 transition-colors">
                  <td className="px-4 py-3">
                    <div className="flex items-center gap-3">
                      <div className="w-10 h-10 bg-brand-100 shrink-0 overflow-hidden">
                        {p.images?.[0]?.url && (
                          <img src={p.images[0].url} alt="" className="w-full h-full object-cover" />
                        )}
                      </div>
                      <span className="font-medium text-brand-950 truncate max-w-[200px]">{p.name}</span>
                    </div>
                  </td>
                  <td className="px-4 py-3 text-brand-500 font-mono text-xs">{p.sku}</td>
                  <td className="px-4 py-3 text-brand-950">{formatPrice(Number(p.price))}</td>
                  <td className="px-4 py-3">
                    <span className={cn('text-xs px-2 py-0.5 font-medium', STATUS_BADGES[p.status] ?? 'bg-brand-50 text-brand-500')}>
                      {p.status}
                    </span>
                  </td>
                  <td className="px-4 py-3">
                    <Link to={`/admin/products/${p.id}`} className="text-xs text-brand-600 hover:text-brand-950 underline">
                      Edit
                    </Link>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        )}
      </div>

      {pagination && pagination.total_pages > 1 && (
        <div className="flex items-center justify-between mt-4 text-sm text-brand-500">
          <span>
            Showing {(page - 1) * pagination.limit + 1}–{Math.min(page * pagination.limit, pagination.total)} of {pagination.total}
          </span>
          <div className="flex gap-2">
            <button onClick={() => setPage(p => Math.max(1, p - 1))} disabled={page === 1} className="btn-secondary px-3 py-1.5 text-xs disabled:opacity-40">Previous</button>
            <button onClick={() => setPage(p => p + 1)} disabled={page >= pagination.total_pages} className="btn-secondary px-3 py-1.5 text-xs disabled:opacity-40">Next</button>
          </div>
        </div>
      )}
    </div>
  )
}
