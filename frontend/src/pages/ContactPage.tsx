import { useState } from 'react'
import { Check } from 'lucide-react'

export default function ContactPage() {
  const [sent, setSent] = useState(false)

  return (
    <div className="min-h-screen">
      <div className="container-lg py-16 max-w-lg">
        <h1 className="font-serif text-4xl font-semibold text-brand-950 mb-2">Contact us</h1>
        <p className="text-brand-500 mb-10">
          We typically respond within 24 hours. For order-related questions, please include your order number.
        </p>

        {sent ? (
          <div className="border border-green-200 bg-green-50 p-8 text-center">
            <Check className="w-8 h-8 text-green-600 mx-auto mb-3" />
            <h2 className="font-medium text-brand-950 mb-2">Message sent</h2>
            <p className="text-sm text-brand-500">We'll get back to you within 24 hours.</p>
          </div>
        ) : (
          <form
            onSubmit={e => { e.preventDefault(); setSent(true) }}
            className="space-y-4"
          >
            <div>
              <label className="label">Name</label>
              <input type="text" className="input" autoComplete="name" required />
            </div>
            <div>
              <label className="label">Email</label>
              <input type="email" className="input" autoComplete="email" required />
            </div>
            <div>
              <label className="label">Subject</label>
              <select className="input">
                <option value="">Select a topic</option>
                <option value="order">Order question</option>
                <option value="return">Returns & refunds</option>
                <option value="product">Product question</option>
                <option value="other">Other</option>
              </select>
            </div>
            <div>
              <label className="label">Message</label>
              <textarea rows={5} className="input resize-none" required />
            </div>
            <button type="submit" className="w-full btn-primary py-4">
              Send message
            </button>
          </form>
        )}

        <div className="mt-12 pt-8 border-t border-brand-100">
          <p className="text-xs uppercase tracking-widest text-brand-400 mb-4">Other ways to reach us</p>
          <div className="space-y-2 text-sm text-brand-600">
            <p>Email: <a href="mailto:hello@maison.com" className="text-brand-950 underline">hello@maison.com</a></p>
            <p>Hours: Monday–Friday, 9 AM – 6 PM EST</p>
          </div>
        </div>
      </div>
    </div>
  )
}
