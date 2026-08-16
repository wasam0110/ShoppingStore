export default function ShippingPage() {
  return (
    <div className="min-h-screen">
      <div className="container-lg py-16 max-w-2xl">
        <h1 className="font-serif text-4xl font-semibold text-brand-950 mb-2">Shipping</h1>
        <p className="text-brand-500 mb-10">Delivery information and rates.</p>
        <div className="space-y-8 text-sm text-brand-600 leading-relaxed">
          <section>
            <h2 className="text-xs uppercase tracking-widest text-brand-700 mb-3">Domestic (US)</h2>
            <div className="border border-brand-100 divide-y divide-brand-100">
              {[
                { method: 'Standard', time: '3–7 business days', cost: 'Free on orders over $150, otherwise $8' },
                { method: 'Express', time: '1–2 business days', cost: '$18' },
                { method: 'Overnight', time: 'Next business day', cost: '$32' },
              ].map(r => (
                <div key={r.method} className="grid grid-cols-3 gap-4 px-4 py-3">
                  <span className="font-medium text-brand-950">{r.method}</span>
                  <span>{r.time}</span>
                  <span>{r.cost}</span>
                </div>
              ))}
            </div>
          </section>
          <section>
            <h2 className="text-xs uppercase tracking-widest text-brand-700 mb-3">International</h2>
            <p>International shipping is available to most countries. Rates and delivery times are calculated at checkout based on your location. Customers are responsible for any import duties or taxes.</p>
          </section>
          <section>
            <h2 className="text-xs uppercase tracking-widest text-brand-700 mb-3">Order processing</h2>
            <p>Orders placed before 2 PM EST on business days ship the same day. Orders placed after 2 PM or on weekends ship the next business day. You'll receive a tracking number by email once your order ships.</p>
          </section>
        </div>
      </div>
    </div>
  )
}
