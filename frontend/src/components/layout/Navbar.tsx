import { useState } from 'react'
import { Link, NavLink, useNavigate } from 'react-router-dom'
import { Search, ShoppingBag, Heart, User, Menu, X } from 'lucide-react'
import { useAuth } from '@/context/AuthContext'
import { useCart } from '@/context/CartContext'
import { cn } from '@/utils'

const navLinks = [
  { to: '/shop', label: 'Shop' },
  { to: '/collections/new-arrivals', label: 'New Arrivals' },
  { to: '/collections/best-sellers', label: 'Best Sellers' },
  { to: '/collections/sale', label: 'Sale' },
]

export default function Navbar() {
  const { isAuthenticated } = useAuth()
  const { itemCount } = useCart()
  const navigate = useNavigate()
  const [mobileOpen, setMobileOpen] = useState(false)
  const [searchOpen, setSearchOpen] = useState(false)
  const [searchQuery, setSearchQuery] = useState('')

  const handleSearch = (e: React.FormEvent) => {
    e.preventDefault()
    if (searchQuery.trim()) {
      navigate(`/search?q=${encodeURIComponent(searchQuery.trim())}`)
      setSearchOpen(false)
      setSearchQuery('')
    }
  }

  return (
    <>
      <header className="sticky top-0 z-40 bg-white border-b border-brand-100">
        <div className="container-xl">
          <div className="flex items-center justify-between h-16">
            {/* Mobile menu button */}
            <button
              className="lg:hidden p-2 -ml-2 text-brand-700 hover:text-brand-950"
              onClick={() => setMobileOpen(true)}
              aria-label="Open menu"
            >
              <Menu className="w-5 h-5" />
            </button>

            {/* Logo */}
            <Link
              to="/"
              className="font-serif text-xl font-semibold tracking-tight text-brand-950 absolute left-1/2 -translate-x-1/2 lg:static lg:translate-x-0"
            >
              MAISON
            </Link>

            {/* Desktop navigation */}
            <nav className="hidden lg:flex items-center gap-8">
              {navLinks.map(({ to, label }) => (
                <NavLink
                  key={to}
                  to={to}
                  className={({ isActive }) =>
                    cn(
                      'text-sm tracking-wide transition-colors pb-0.5 border-b',
                      isActive
                        ? 'text-brand-950 border-brand-950'
                        : 'text-brand-600 border-transparent hover:text-brand-950 hover:border-brand-300'
                    )
                  }
                >
                  {label}
                </NavLink>
              ))}
            </nav>

            {/* Actions */}
            <div className="flex items-center gap-1">
              <button
                onClick={() => setSearchOpen(true)}
                className="p-2 text-brand-700 hover:text-brand-950 transition-colors"
                aria-label="Search"
              >
                <Search className="w-5 h-5" />
              </button>

              {isAuthenticated && (
                <Link
                  to="/account/wishlist"
                  className="p-2 text-brand-700 hover:text-brand-950 transition-colors hidden sm:block"
                  aria-label="Wishlist"
                >
                  <Heart className="w-5 h-5" />
                </Link>
              )}

              <Link
                to={isAuthenticated ? '/account' : '/login'}
                className="p-2 text-brand-700 hover:text-brand-950 transition-colors hidden sm:block"
                aria-label="Account"
              >
                <User className="w-5 h-5" />
              </Link>

              <Link
                to="/cart"
                className="p-2 text-brand-700 hover:text-brand-950 transition-colors relative"
                aria-label={`Cart (${itemCount} items)`}
              >
                <ShoppingBag className="w-5 h-5" />
                {itemCount > 0 && (
                  <span className="absolute -top-0.5 -right-0.5 w-4 h-4 bg-brand-950 text-white text-[10px] font-medium flex items-center justify-center">
                    {itemCount > 99 ? '99+' : itemCount}
                  </span>
                )}
              </Link>
            </div>
          </div>
        </div>
      </header>

      {/* Search overlay */}
      {searchOpen && (
        <div className="fixed inset-0 z-50 bg-white">
          <div className="container-xl py-6">
            <div className="flex items-center gap-4">
              <form onSubmit={handleSearch} className="flex-1">
                <div className="relative">
                  <Search className="absolute left-4 top-1/2 -translate-y-1/2 w-5 h-5 text-brand-400" />
                  <input
                    type="search"
                    value={searchQuery}
                    onChange={(e) => setSearchQuery(e.target.value)}
                    placeholder="Search products…"
                    className="w-full pl-12 pr-4 py-4 text-lg border-b-2 border-brand-950 outline-none bg-transparent"
                    autoFocus
                  />
                </div>
              </form>
              <button
                onClick={() => setSearchOpen(false)}
                className="p-2 text-brand-700 hover:text-brand-950"
                aria-label="Close search"
              >
                <X className="w-6 h-6" />
              </button>
            </div>
          </div>
        </div>
      )}

      {/* Mobile navigation */}
      {mobileOpen && (
        <div className="fixed inset-0 z-50 lg:hidden">
          <div
            className="absolute inset-0 bg-black/40"
            onClick={() => setMobileOpen(false)}
          />
          <div className="absolute inset-y-0 left-0 w-80 bg-white shadow-xl flex flex-col">
            <div className="flex items-center justify-between px-6 py-4 border-b border-brand-100">
              <span className="font-serif text-lg font-semibold">MAISON</span>
              <button
                onClick={() => setMobileOpen(false)}
                className="p-1 text-brand-700"
                aria-label="Close menu"
              >
                <X className="w-5 h-5" />
              </button>
            </div>
            <nav className="flex-1 px-6 py-6 space-y-1">
              {navLinks.map(({ to, label }) => (
                <NavLink
                  key={to}
                  to={to}
                  onClick={() => setMobileOpen(false)}
                  className={({ isActive }) =>
                    cn(
                      'block py-3 text-base border-b border-brand-50',
                      isActive ? 'text-brand-950 font-medium' : 'text-brand-700'
                    )
                  }
                >
                  {label}
                </NavLink>
              ))}
            </nav>
            <div className="px-6 py-6 border-t border-brand-100 space-y-3">
              <Link
                to={isAuthenticated ? '/account' : '/login'}
                onClick={() => setMobileOpen(false)}
                className="flex items-center gap-3 text-brand-700"
              >
                <User className="w-5 h-5" />
                {isAuthenticated ? 'My Account' : 'Sign In'}
              </Link>
              {isAuthenticated && (
                <Link
                  to="/account/wishlist"
                  onClick={() => setMobileOpen(false)}
                  className="flex items-center gap-3 text-brand-700"
                >
                  <Heart className="w-5 h-5" />
                  Wishlist
                </Link>
              )}
            </div>
          </div>
        </div>
      )}
    </>
  )
}
