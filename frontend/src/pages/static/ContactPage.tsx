export default function ContactPage() {
  return (
    <div className="min-h-screen">
      <div className="container-lg py-16 max-w-xl">
        <h1 className="font-serif text-4xl font-semibold text-brand-950 mb-2">Contact us</h1>
        <p className="text-brand-500 mb-8">We typically respond within 24 hours.</p>
        <form className="space-y-4" onSubmit={e => e.preventDefault()}>
          <div>
            <label className="label">Name</label>
            <input type="text" className="input" autoComplete="name" />
          </div>
          <div>
            <label className="label">Email</label>
            <input type="email" className="input" autoComplete="email" />
          </div>
          <div>
            <label className="label">Subject</label>
            <input type="text" className="input" />
          </div>
          <div>
            <label className="label">Message</label>
            <textarea rows={5} className="input resize-none" />
          </div>
          <button type="submit" className="btn-primary w-full py-3">Send message</button>
        </form>
      </div>
    </div>
  )
}
