export default function AboutPage() {
  return (
    <div className="min-h-screen">
      <div className="bg-brand-950 text-white py-24">
        <div className="container-lg text-center">
          <p className="text-xs uppercase tracking-widest text-brand-400 mb-4">Our story</p>
          <h1 className="font-serif text-5xl font-semibold">Built to last.</h1>
        </div>
      </div>
      <div className="container-lg py-16 max-w-2xl">
        <div className="prose prose-lg text-brand-600">
          <p className="text-xl text-brand-950 font-medium leading-relaxed mb-6">
            We started with a simple belief: clothing should outlast trends.
          </p>
          <p className="leading-relaxed mb-4">
            Every piece we make starts with the question — will this still feel right in ten years?
            We choose materials for longevity, cut for versatility, and design for the person who
            values substance over novelty.
          </p>
          <p className="leading-relaxed">
            No seasonal collections. No fast-fashion cycles. Just considered pieces, made well,
            that earn their place in your wardrobe.
          </p>
        </div>
      </div>
    </div>
  )
}
