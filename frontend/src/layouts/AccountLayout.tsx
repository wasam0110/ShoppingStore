import { NavLink, Outlet } from 'react-router-dom'
import { User, Package, Heart, MapPin, Shield, Bell, LogOut } from 'lucide-react'
import { useAuth } from '@/context/AuthContext'
import { cn } from '@/utils'

const navItems = [
  { to: '/account', label: 'Overview', icon: User, end: true },
  { to: '/account/orders', label: 'Orders', icon: Package },
  { to: '/account/wishlist', label: 'Wishlist', icon: Heart },
  { to: '/account/addresses', label: 'Addresses', icon: MapPin },
  { to: '/account/profile', label: 'Profile', icon: User },
  { to: '/account/security', label: 'Security', icon: Shield },
  { to: '/account/notifications', label: 'Notifications', icon: Bell },
]

export default function AccountLayout() {
  const { signOut, profile } = useAuth()

  return (
    <div className="container-xl py-12">
      <div className="grid grid-cols-1 lg:grid-cols-4 gap-12">
        {/* Sidebar */}
        <aside className="lg:col-span-1">
          <div className="mb-8">
            <p className="text-xs uppercase tracking-widest text-brand-500 mb-1">Account</p>
            <p className="font-medium text-brand-950">
              {profile?.full_name ?? profile?.email}
            </p>
          </div>

          <nav className="space-y-1">
            {navItems.map(({ to, label, icon: Icon, end }) => (
              <NavLink
                key={to}
                to={to}
                end={end}
                className={({ isActive }) =>
                  cn(
                    'flex items-center gap-3 px-3 py-2.5 text-sm transition-colors',
                    isActive
                      ? 'text-brand-950 font-medium bg-brand-50'
                      : 'text-brand-600 hover:text-brand-950 hover:bg-brand-50'
                  )
                }
              >
                <Icon className="w-4 h-4" />
                {label}
              </NavLink>
            ))}

            <button
              onClick={() => signOut()}
              className="flex items-center gap-3 px-3 py-2.5 text-sm text-brand-600 hover:text-brand-950 hover:bg-brand-50 w-full transition-colors"
            >
              <LogOut className="w-4 h-4" />
              Sign out
            </button>
          </nav>
        </aside>

        {/* Content */}
        <div className="lg:col-span-3">
          <Outlet />
        </div>
      </div>
    </div>
  )
}
