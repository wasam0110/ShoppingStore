import { Link } from 'react-router-dom'
import { ArrowRight } from 'lucide-react'

export default function AboutPage() {
  return (
    <div className="min-h-screen">
      {/* Hero */}
      <div className="bg-brand-950 text-white py-28">
        <div className="container-lg text-center">
          <p className="text-xs uppercase tracking-widest text-brand-400 mb-4">Our story</p>
          <h1 className="font-serif text-5xl md:text-7xl font-semibold leading-none mb-6">
            Built to last.
            <br />
            Worn to live.
          </h1>
        </div>
      </div>

      {/* Story */}
      <div className="container-lg py-20 max-w-3xl">
        <div className="grid md:grid-cols-2 gap-16">
          <div>
            <p className="text-xs uppercase tracking-widest text-brand-400 mb-6">The belief</p>
            <h2 className="font-serif text-3xl font-semibold text-brand-950 mb-6">
              Clothing should outlast trends.
            </h2>
            <p className="text-brand-600 leading-relaxed mb-4">
              We started MAISON with a simple conviction: the best things are made to be used, worn,
              and loved for years — not replaced at the end of each season.
            </p>
            <p className="text-brand-600 leading-relaxed">
              Every fabric we choose, every cut we refine, every piece we release asks the same
              question: will this still feel right in ten years?
            </p>
          </div>
          <div>
            <p className="text-xs uppercase tracking-widest text-brand-400 mb-6">The practice</p>
            <h2 className="font-serif text-3xl font-semibold text-brand-950 mb-6">
              No seasonal cycles. Just good things.
            </h2>
            <p className="text-brand-600 leading-relaxed mb-4">
              We don't do collections in the traditional sense. We add pieces when they're ready —
              when the material is right and the fit has been tested across enough bodies to know
              it works.
            </p>
            <p className="text-brand-600 leading-relaxed">
              Most of what we make is available year-round. Because a great white shirt or a perfect
              heavyweight sweater isn't seasonal.
            </p>
          </div>
        </div>

        {/* Values */}
        <div className="mt-20 grid md:grid-cols-3 gap-8 border-t border-brand-100 pt-16">
          {[
            { title: 'Materials', desc: 'We use natural fibers from suppliers who share our standards: organic cotton, merino wool, linen. Never synthetics where they can be avoided.' },
            { title: 'Manufacturing', desc: 'Made in small-batch runs by factories we visit and know. Fair wages, safe conditions, and the space to do the work properly.' },
            { title: 'Longevity', desc: 'We reinforce stress points, use heavy-duty hardware, and design pieces with repairs in mind. We offer a lifetime repair service on every item.' },
          ].map(v => (
            <div key={v.title}>
              <h3 className="font-medium text-brand-950 mb-2">{v.title}</h3>
              <p className="text-sm text-brand-500 leading-relaxed">{v.desc}</p>
            </div>
          ))}
        </div>

        <div className="mt-16 text-center">
          <Link to="/shop" className="inline-flex items-center gap-2 btn-primary px-10 py-4">
            Shop the collection <ArrowRight className="w-4 h-4" />
          </Link>
        </div>
      </div>
    </div>
  )
}
