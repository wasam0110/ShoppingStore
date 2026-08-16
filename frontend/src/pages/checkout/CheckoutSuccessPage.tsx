import { Link, useSearchParams } from 'react-router-dom'
import { CheckCircle } from 'lucide-react'

export default function CheckoutSuccessPage() {
  const [params] = useSearchParams()
  const orderId = params.get('order')

  return (
    <div className="min-h-screen flex items-center justify-center bg-brand-50 px-4">
      <div className="max-w-md w-full bg-white p-10 text-center shadow-sm">
        <div className="w-16 h-16 bg-green-100 rounded-full flex items-center justify-center mx-auto mb-6">
          <CheckCircle className="w-8 h-8 text-green-600" />
        </div>
        <h1 className="font-serif text-3xl font-semibold text-brand-950 mb-3">Order confirmed</h1>
        <p className="text-brand-500 text-sm mb-8">
          Thank you for your purchase. We'll send you a confirmation email with your order details.
        </p>
        <div className="space-y-3">
          {orderId && (
            <Link to={`/account/orders/${orderId}`} className="block btn-primary w-full py-3">
              View order
            </Link>
          )}
          <Link to="/shop" className="block btn-secondary w-full py-3">
            Continue shopping
          </Link>
        </div>
      </div>
    </div>
  )
}
