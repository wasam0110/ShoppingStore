export default function TermsPage() {
  return (
    <div className="min-h-screen">
      <div className="container-lg py-16 max-w-2xl">
        <h1 className="font-serif text-4xl font-semibold text-brand-950 mb-2">Terms of Service</h1>
        <p className="text-brand-400 text-sm mb-10">Last updated: January 2025</p>
        <div className="space-y-6 text-sm text-brand-600 leading-relaxed">
          <section>
            <h2 className="font-medium text-brand-950 mb-2">Acceptance of terms</h2>
            <p>By using this website or placing an order, you agree to these Terms of Service. If you do not agree, please do not use our services.</p>
          </section>
          <section>
            <h2 className="font-medium text-brand-950 mb-2">Orders and payment</h2>
            <p>All orders are subject to acceptance and availability. We reserve the right to refuse or cancel any order. Prices are in USD and subject to change without notice. Payment is processed at the time of order.</p>
          </section>
          <section>
            <h2 className="font-medium text-brand-950 mb-2">Intellectual property</h2>
            <p>All content on this website — including images, text, and design — is our property. You may not reproduce, distribute, or create derivative works without our written permission.</p>
          </section>
          <section>
            <h2 className="font-medium text-brand-950 mb-2">Limitation of liability</h2>
            <p>To the fullest extent permitted by law, we are not liable for any indirect, incidental, or consequential damages arising from your use of our services or products.</p>
          </section>
          <section>
            <h2 className="font-medium text-brand-950 mb-2">Governing law</h2>
            <p>These terms are governed by the laws of the State of New York, without regard to conflict of law provisions.</p>
          </section>
        </div>
      </div>
    </div>
  )
}
