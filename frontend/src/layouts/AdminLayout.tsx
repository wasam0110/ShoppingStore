import { NavLink, Outlet, Link } from 'react-router-dom'
import {
  LayoutDashboard, Package, Boxes, ShoppingBag, Users,
  Tag, FolderOpen, Star, Ticket, FileText, BarChart3,
  Settings, ClipboardList, LogOut, ChevronRight,
} from 'lucide-react'
import { useAuth } from '@/context/AuthContext'
import { cn } from '@/utils'

const navGroups = [
  {
    label: 'Overview',
    items: [
      { to: '/admin', label: 'Dashboard', icon: LayoutDashboard, end: true },
      { to: '/admin/analytics', label: 'Analytics', icon: BarChart3 },
    ],
  },
  {
    label: 'Catalog',
    items: [
      { to: '/admin/products', label: 'Products', icon: Package },
      { to: '/admin/inventory', label: 'Inventory', icon: Boxes },
      { to: '/admin/categories', label: 'Categories', icon: FolderOpen },
      { to: '/admin/collections', label: 'Collections', icon: Tag },
    ],
  },
  {
    label: 'Commerce',
    items: [
      { to: '/admin/orders', label: 'Orders', icon: ShoppingBag },
      { to: '/admin/customers', label: 'Customers', icon: Users },
      { to: '/admin/reviews', label: 'Reviews', icon: Star },
      { to: '/admin/coupons', label: 'Coupons', icon: Ticket },
    ],
  },
  {
    label: 'Content',
    items: [
      { to: '/admin/content', label: 'CMS', icon: FileText },
    ],
  },
  {
    label: 'System',
    items: [
      { to: '/admin/settings', label: 'Settings', icon: Settings },
      { to: '/admin/audit-logs', label: 'Audit Logs', icon: ClipboardList },
    ],
  },
]

export default function AdminLayout() {
  const { signOut } = useAuth()

  return (
    <div className="flex h-screen bg-brand-50">
      {/* Sidebar */}
      <aside className="w-64 bg-white border-r border-brand-100 flex flex-col flex-shrink-0">
        {/* Logo */}
        <div className="px-6 py-5 border-b border-brand-100">
          <Link to="/admin" className="flex items-center gap-2">
            <span className="font-serif text-lg font-semibold text-brand-950">
              Fashion Store
            </span>
            <span className="text-xs text-brand-500 bg-brand-100 px-1.5 py-0.5">
              Admin
            </span>
          </Link>
        </div>

        {/* Nav */}
        <nav className="flex-1 overflow-y-auto px-3 py-4 space-y-6">
          {navGroups.map((group) => (
            <div key={group.label}>
              <p className="px-3 text-[10px] uppercase tracking-widest text-brand-400 mb-2">
                {group.label}
              </p>
              <div className="space-y-0.5">
                {group.items.map(({ to, label, icon: Icon, end }) => (
                  <NavLink
                    key={to}
                    to={to}
                    end={end}
                    className={({ isActive }) =>
                      cn(
                        'flex items-center gap-3 px-3 py-2 text-sm rounded-sm transition-colors',
                        isActive
                          ? 'bg-brand-950 text-white'
                          : 'text-brand-600 hover:text-brand-950 hover:bg-brand-50'
                      )
                    }
                  >
                    <Icon className="w-4 h-4" />
                    {label}
                  </NavLink>
                ))}
              </div>
            </div>
          ))}
        </nav>

        {/* Footer */}
        <div className="px-3 py-4 border-t border-brand-100 space-y-1">
          <Link
            to="/"
            className="flex items-center gap-3 px-3 py-2 text-sm text-brand-600 hover:text-brand-950 hover:bg-brand-50 rounded-sm transition-colors"
          >
            <ChevronRight className="w-4 h-4 rotate-180" />
            View store
          </Link>
          <button
            onClick={() => signOut()}
            className="flex items-center gap-3 px-3 py-2 text-sm text-brand-600 hover:text-brand-950 hover:bg-brand-50 w-full rounded-sm transition-colors"
          >
            <LogOut className="w-4 h-4" />
            Sign out
          </button>
        </div>
      </aside>

      {/* Main content */}
      <div className="flex-1 flex flex-col overflow-hidden">
        <main className="flex-1 overflow-y-auto">
          <Outlet />
        </main>
      </div>
    </div>
  )
}
