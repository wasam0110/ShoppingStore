import { Link } from 'react-router-dom'
export default function ReturnsPage() {
  return (
    <div className="min-h-screen">
      <div className="container-lg py-16 max-w-2xl">
        <h1 className="font-serif text-4xl font-semibold text-brand-950 mb-2">Returns & Refunds</h1>
        <p className="text-brand-500 mb-10">Our 30-day return policy.</p>
        <div className="space-y-8 text-sm text-brand-600 leading-relaxed">
          <section>
            <h2 className="text-xs uppercase tracking-widest text-brand-700 mb-3">Return policy</h2>
            <p>We accept returns within <strong className="text-brand-950">30 days</strong> of the delivery date. Items must be unworn, unwashed, and returned in their original condition with all tags attached. Final sale items cannot be returned.</p>
          </section>
          <section>
            <h2 className="text-xs uppercase tracking-widest text-brand-700 mb-3">How to return</h2>
            <ol className="list-decimal list-inside space-y-2">
              <li>Log in and visit <Link to="/account/orders" className="text-brand-950 underline">My Orders</Link></li>
              <li>Select the order and items you'd like to return</li>
              <li>Print the prepaid return label we email you</li>
              <li>Drop off at any carrier location</li>
            </ol>
          </section>
          <section>
            <h2 className="text-xs uppercase tracking-widest text-brand-700 mb-3">Refunds</h2>
            <p>Once we receive and inspect your return (typically 3–5 business days), your refund will be processed to the original payment method within 5–10 business days. Original shipping charges are non-refundable.</p>
          </section>
          <section>
            <h2 className="text-xs uppercase tracking-widest text-brand-700 mb-3">Exchanges</h2>
            <p>We don't offer direct exchanges. To get a different size or color, return your original item for a refund and place a new order.</p>
          </section>
        </div>
      </div>
    </div>
  )
}
