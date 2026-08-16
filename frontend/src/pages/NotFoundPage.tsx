import { Link } from 'react-router-dom'
export default function NotFoundPage() {
  return (
    <div className="min-h-[60vh] flex items-center justify-center px-4">
      <div className="text-center">
        <p className="text-xs uppercase tracking-widest text-brand-400 mb-4">404</p>
        <h1 className="font-serif text-4xl font-semibold text-brand-950 mb-4">Page not found</h1>
        <p className="text-brand-500 mb-8">The page you're looking for doesn't exist or has been moved.</p>
        <div className="flex gap-4 justify-center">
          <Link to="/" className="btn-primary px-8 py-3">Go home</Link>
          <Link to="/shop" className="btn-secondary px-8 py-3">Shop all</Link>
        </div>
      </div>
    </div>
  )
}
