import { Link } from 'react-router-dom'
import { Globe, Mail } from 'lucide-react'

const footerLinks = {
  Shop: [
    { label: 'New Arrivals', to: '/collections/new-arrivals' },
    { label: 'Best Sellers', to: '/collections/best-sellers' },
    { label: 'All Products', to: '/shop' },
    { label: 'Sale', to: '/collections/sale' },
  ],
  Help: [
    { label: 'Shipping & Returns', to: '/shipping' },
    { label: 'Size Guide', to: '/size-guide' },
    { label: 'FAQ', to: '/faq' },
    { label: 'Contact', to: '/contact' },
  ],
  Brand: [
    { label: 'About', to: '/about' },
    { label: 'Privacy Policy', to: '/privacy' },
    { label: 'Terms of Service', to: '/terms' },
  ],
}

export default function Footer() {
  return (
    <footer className="bg-brand-950 text-white">
      <div className="max-w-8xl mx-auto px-4 sm:px-6 lg:px-8 py-16">
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-5 gap-12">
          {/* Brand */}
          <div className="lg:col-span-2">
            <Link to="/" className="font-serif text-2xl font-semibold tracking-tight">
              MAISON
            </Link>
            <p className="mt-4 text-brand-400 text-sm leading-relaxed max-w-xs">
              Premium clothing crafted for the modern individual. Timeless design, sustainable materials.
            </p>
            <div className="flex items-center gap-4 mt-6">
              <a
                href="https://instagram.com"
                target="_blank"
                rel="noopener noreferrer"
                className="text-brand-400 hover:text-white transition-colors"
                aria-label="Follow us on Instagram"
              >
                <Globe className="w-5 h-5" />
              </a>
              <a
                href="mailto:hello@maison.com"
                className="text-brand-400 hover:text-white transition-colors"
                aria-label="Contact us by email"
              >
                <Mail className="w-5 h-5" />
              </a>
            </div>
          </div>

          {/* Links */}
          {Object.entries(footerLinks).map(([title, links]) => (
            <div key={title}>
              <h3 className="text-xs uppercase tracking-widest text-brand-400 mb-4">
                {title}
              </h3>
              <ul className="space-y-3">
                {links.map(({ label, to }) => (
                  <li key={to}>
                    <Link
                      to={to}
                      className="text-sm text-brand-300 hover:text-white transition-colors"
                    >
                      {label}
                    </Link>
                  </li>
                ))}
              </ul>
            </div>
          ))}
        </div>

        {/* Bottom bar */}
        <div className="mt-16 pt-8 border-t border-brand-800 flex flex-col sm:flex-row items-center justify-between gap-4">
          <p className="text-xs text-brand-500">
            © {new Date().getFullYear()} Maison. All rights reserved.
          </p>
          <p className="text-xs text-brand-500">
            Payments secured by Stripe
          </p>
        </div>
      </div>
    </footer>
  )
}
