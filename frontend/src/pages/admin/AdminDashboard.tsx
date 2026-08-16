/**
 * Admin Dashboard — metrics overview.
 * All data from /api/v1/admin/analytics/overview (requires analytics.read permission).
 */

import { useQuery } from '@tanstack/react-query'
import { Package, Users, ShoppingBag, TrendingUp, AlertTriangle, Clock } from 'lucide-react'
import { apiClient } from '@/lib/api-client'
import { formatPrice } from '@/utils'

interface OverviewMetrics {
  revenue: number
  orders: number
  customers: number
  products: number
  pending_orders: number
  low_stock_variants: number
  average_order_value: number
}

function MetricCard({
  label,
  value,
  icon: Icon,
  sub,
  alert,
}: {
  label: string
  value: string | number
  icon: React.ElementType
  sub?: string
  alert?: boolean
}) {
  return (
    <div className={`border p-5 ${alert ? 'border-amber-200 bg-amber-50' : 'border-brand-100 bg-white'}`}>
      <div className="flex items-center justify-between mb-3">
        <span className="text-xs uppercase tracking-widest text-brand-400">{label}</span>
        <Icon className={`w-4 h-4 ${alert ? 'text-amber-500' : 'text-brand-300'}`} />
      </div>
      <p className={`text-2xl font-semibold ${alert ? 'text-amber-700' : 'text-brand-950'}`}>{value}</p>
      {sub && <p className="text-xs text-brand-400 mt-1">{sub}</p>}
    </div>
  )
}

export default function AdminDashboard() {
  const { data: metrics, isLoading } = useQuery<OverviewMetrics>({
    queryKey: ['admin', 'analytics', 'overview'],
    queryFn: async () => {
      const { data } = await apiClient.get('/api/v1/admin/analytics/overview')
      return data.data
    },
    refetchInterval: 60_000,
  })

  const adminLinks = [
    { label: 'Products', href: '/admin/products', desc: 'Manage catalog' },
    { label: 'Orders', href: '/admin/orders', desc: 'Fulfillment & tracking' },
    { label: 'Inventory', href: '/admin/inventory', desc: 'Stock levels' },
    { label: 'Customers', href: '/admin/customers', desc: 'Account management' },
    { label: 'Reviews', href: '/admin/reviews', desc: 'Moderation queue' },
    { label: 'Content', href: '/admin/content', desc: 'CMS & pages' },
    { label: 'Coupons', href: '/admin/coupons', desc: 'Discount codes' },
    { label: 'Analytics', href: '/admin/analytics', desc: 'Reports' },
  ]

  return (
    <div>
      <h1 className="font-serif text-2xl font-semibold text-brand-950 mb-6">Dashboard</h1>

      {isLoading ? (
        <div className="grid grid-cols-2 md:grid-cols-4 gap-4 mb-8">
          {[1, 2, 3, 4, 5, 6].map(i => (
            <div key={i} className="h-24 bg-brand-100 animate-pulse border border-brand-100" />
          ))}
        </div>
      ) : metrics ? (
        <div className="grid grid-cols-2 md:grid-cols-3 lg:grid-cols-4 gap-4 mb-8">
          <MetricCard
            label="Revenue"
            value={formatPrice(metrics.revenue)}
            icon={TrendingUp}
          />
          <MetricCard
            label="Orders"
            value={metrics.orders.toLocaleString()}
            icon={ShoppingBag}
            sub={`${metrics.pending_orders} pending`}
          />
          <MetricCard
            label="Customers"
            value={metrics.customers.toLocaleString()}
            icon={Users}
          />
          <MetricCard
            label="Products"
            value={metrics.products.toLocaleString()}
            icon={Package}
          />
          <MetricCard
            label="Avg Order Value"
            value={formatPrice(metrics.average_order_value)}
            icon={TrendingUp}
          />
          <MetricCard
            label="Pending Orders"
            value={metrics.pending_orders}
            icon={Clock}
            alert={metrics.pending_orders > 10}
          />
          <MetricCard
            label="Low Stock"
            value={metrics.low_stock_variants}
            icon={AlertTriangle}
            sub="variants at threshold"
            alert={metrics.low_stock_variants > 0}
          />
        </div>
      ) : null}

      {/* Quick navigation */}
      <h2 className="text-xs uppercase tracking-widest text-brand-400 mb-4">Quick access</h2>
      <div className="grid grid-cols-2 md:grid-cols-4 gap-3">
        {adminLinks.map(link => (
          <a
            key={link.href}
            href={link.href}
            className="border border-brand-100 bg-white p-4 hover:border-brand-400 transition-colors group"
          >
            <p className="text-sm font-medium text-brand-950 group-hover:text-brand-700">
              {link.label}
            </p>
            <p className="text-xs text-brand-400 mt-0.5">{link.desc}</p>
          </a>
        ))}
      </div>
    </div>
  )
}
