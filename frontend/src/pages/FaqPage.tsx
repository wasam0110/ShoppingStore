import { useState } from 'react'
import { ChevronDown, ChevronUp } from 'lucide-react'
import { useQuery } from '@tanstack/react-query'
import { apiClient } from '@/lib/api-client'

interface FAQ { id: string; question: string; answer: string; category: string | null }

function FAQItem({ faq }: { faq: FAQ }) {
  const [open, setOpen] = useState(false)
  return (
    <div className="border-b border-brand-100">
      <button onClick={() => setOpen(o => !o)} className="flex items-center justify-between w-full py-4 text-left" aria-expanded={open}>
        <span className="text-sm font-medium text-brand-950">{faq.question}</span>
        {open ? <ChevronUp className="w-4 h-4 text-brand-400 shrink-0 ml-4" /> : <ChevronDown className="w-4 h-4 text-brand-400 shrink-0 ml-4" />}
      </button>
      {open && <div className="pb-4 text-sm text-brand-600 leading-relaxed">{faq.answer}</div>}
    </div>
  )
}

const DEFAULT_FAQS = [
  { id: '1', question: 'What is your return policy?', answer: 'We accept returns within 30 days of delivery. Items must be unworn with original tags attached. Initiate a return from your account dashboard.', category: 'returns' },
  { id: '2', question: 'How long does shipping take?', answer: 'Standard shipping takes 3–7 business days. Express (1–2 business days) is available at checkout. Free standard shipping on orders over $150.', category: 'shipping' },
  { id: '3', question: 'Do you ship internationally?', answer: 'Yes, we ship to most countries worldwide. International shipping rates and delivery times vary by destination.', category: 'shipping' },
  { id: '4', question: 'How do I find my size?', answer: 'Visit our Size Guide page for detailed measurements. When in doubt, we recommend sizing up. Our team is happy to help via the contact form.', category: 'sizing' },
  { id: '5', question: 'How do I care for my garments?', answer: 'Care instructions are printed on every garment label and listed on each product page. Most pieces can be machine washed cold on a gentle cycle.', category: 'care' },
]

export default function FaqPage() {
  const { data: faqs = DEFAULT_FAQS } = useQuery<FAQ[]>({
    queryKey: ['faqs'],
    queryFn: async () => {
      try {
        const { data } = await apiClient.get('/api/v1/content/faqs')
        return data.data?.length ? data.data : DEFAULT_FAQS
      } catch { return DEFAULT_FAQS }
    },
  })

  const categories = [...new Set(faqs.map(f => f.category).filter(Boolean))]

  return (
    <div className="min-h-screen">
      <div className="container-lg py-16 max-w-2xl">
        <h1 className="font-serif text-4xl font-semibold text-brand-950 mb-2">FAQ</h1>
        <p className="text-brand-500 mb-10">Answers to common questions.</p>
        {categories.map(cat => (
          <div key={cat} className="mb-8">
            <h2 className="text-xs uppercase tracking-widest text-brand-400 mb-3">{cat}</h2>
            {faqs.filter(f => f.category === cat).map(faq => <FAQItem key={faq.id} faq={faq} />)}
          </div>
        ))}
        {faqs.filter(f => !f.category).map(faq => <FAQItem key={faq.id} faq={faq} />)}
      </div>
    </div>
  )
}
