import { Link } from 'react-router-dom'
import { XCircle } from 'lucide-react'

export default function CheckoutFailedPage() {
  return (
    <div className="min-h-screen flex items-center justify-center bg-brand-50 px-4">
      <div className="max-w-md w-full bg-white p-10 text-center shadow-sm">
        <div className="w-16 h-16 bg-red-100 rounded-full flex items-center justify-center mx-auto mb-6">
          <XCircle className="w-8 h-8 text-red-500" />
        </div>
        <h1 className="font-serif text-3xl font-semibold text-brand-950 mb-3">Payment failed</h1>
        <p className="text-brand-500 text-sm mb-8">
          Your payment could not be processed. Your cart has been preserved. Please try again.
        </p>
        <div className="space-y-3">
          <Link to="/checkout" className="block btn-primary w-full py-3">Try again</Link>
          <Link to="/cart" className="block btn-secondary w-full py-3">Return to cart</Link>
        </div>
      </div>
    </div>
  )
}
