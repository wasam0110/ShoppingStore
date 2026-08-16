/**
 * Homepage — editorial premium fashion storefront.
 * CMS-driven sections; content fetched from the API.
 * Designed to feel like a premium fashion brand.
 */

import { Link } from 'react-router-dom'
import { ArrowRight, ChevronRight } from 'lucide-react'
import { motion } from 'framer-motion'
import { useFeaturedProducts, useNewArrivals, useCollections } from '@/services/products'
import { formatPrice, discountPercent } from '@/utils'
import type { Product, Collection } from '@/types'

// ===========================
// Product Card
// ===========================

function ProductCard({ product }: { product: Product }) {
  const primaryImage = product.images?.find(i => i.is_primary)?.url
    ?? product.images?.[0]?.url
    ?? null

  const hasDiscount =
    product.compare_at_price && Number(product.compare_at_price) > Number(product.price)
  const discount = hasDiscount
    ? discountPercent(Number(product.price), Number(product.compare_at_price))
    : 0

  return (
    <Link
      to={`/products/${product.slug}`}
      className="group block"
      aria-label={`View ${product.name}`}
    >
      <div className="relative overflow-hidden bg-brand-50 aspect-[3/4]">
        {primaryImage ? (
          <img
            src={primaryImage}
            alt={product.name}
            className="w-full h-full object-cover transition-transform duration-700 group-hover:scale-105"
            loading="lazy"
          />
        ) : (
          <div className="w-full h-full flex items-center justify-center bg-brand-100">
            <span className="text-brand-300 text-sm">No image</span>
          </div>
        )}
        {hasDiscount && (
          <span className="absolute top-3 left-3 bg-white px-2 py-1 text-xs font-medium text-brand-950 tracking-wide">
            -{discount}%
          </span>
        )}
      </div>
      <div className="mt-3 space-y-1">
        <h3 className="text-sm font-medium text-brand-950 group-hover:text-brand-600 transition-colors">
          {product.name}
        </h3>
        <div className="flex items-center gap-2">
          <span className="text-sm text-brand-950">{formatPrice(Number(product.price))}</span>
          {hasDiscount && (
            <span className="text-xs text-brand-400 line-through">
              {formatPrice(Number(product.compare_at_price))}
            </span>
          )}
        </div>
      </div>
    </Link>
  )
}

// ===========================
// Product Grid Skeleton
// ===========================

function ProductSkeleton() {
  return (
    <div className="animate-pulse">
      <div className="bg-brand-100 aspect-[3/4]" />
      <div className="mt-3 space-y-2">
        <div className="h-4 bg-brand-100 rounded w-3/4" />
        <div className="h-4 bg-brand-100 rounded w-1/3" />
      </div>
    </div>
  )
}

// ===========================
// Collection Card
// ===========================

function CollectionCard({ collection }: { collection: Collection }) {
  return (
    <Link
      to={`/collections/${collection.slug}`}
      className="group relative overflow-hidden bg-brand-50 aspect-square flex items-end"
    >
      {collection.image_url && (
        <img
          src={collection.image_url}
          alt={collection.name}
          className="absolute inset-0 w-full h-full object-cover transition-transform duration-700 group-hover:scale-105"
          loading="lazy"
        />
      )}
      <div className="relative z-10 w-full p-6 bg-gradient-to-t from-black/60 to-transparent">
        <h3 className="font-serif text-xl font-medium text-white">{collection.name}</h3>
        <span className="mt-1 inline-flex items-center gap-1 text-xs text-white/80 group-hover:text-white transition-colors">
          Shop now <ChevronRight className="w-3 h-3" />
        </span>
      </div>
    </Link>
  )
}

// ===========================
// Section Components
// ===========================

const fadeUp = {
  hidden: { opacity: 0, y: 24 },
  visible: { opacity: 1, y: 0, transition: { duration: 0.6 } },
}

function HeroSection() {
  return (
    <section className="relative h-[90vh] min-h-[600px] overflow-hidden bg-brand-50">
      {/* Hero image placeholder — replaced by CMS image_url */}
      <div className="absolute inset-0 bg-gradient-to-r from-brand-950/60 to-transparent" />
      <div className="absolute inset-0 flex flex-col justify-end pb-20 px-8 md:px-16 lg:px-24">
        <motion.div
          initial="hidden"
          animate="visible"
          variants={fadeUp}
          className="max-w-xl"
        >
          <p className="text-xs uppercase tracking-widest text-white/70 mb-4">
            New Collection
          </p>
          <h1 className="font-serif text-5xl md:text-7xl font-semibold text-white leading-none mb-6">
            The Essentials
            <br />
            Edit
          </h1>
          <p className="text-white/80 text-lg mb-8 leading-relaxed">
            Timeless pieces crafted for every occasion.
            Premium materials, minimal design.
          </p>
          <div className="flex flex-wrap gap-4">
            <Link
              to="/collections/new-arrivals"
              className="inline-flex items-center gap-2 bg-white text-brand-950 px-8 py-4 text-sm font-medium tracking-wide hover:bg-brand-100 transition-colors"
            >
              Shop Collection
              <ArrowRight className="w-4 h-4" />
            </Link>
            <Link
              to="/shop"
              className="inline-flex items-center gap-2 border border-white text-white px-8 py-4 text-sm font-medium tracking-wide hover:bg-white/10 transition-colors"
            >
              View All
            </Link>
          </div>
        </motion.div>
      </div>
    </section>
  )
}

// AnnouncementStrip is rendered in StorefrontLayout — kept here for reference

// ===========================
// Main Homepage
// ===========================

export default function HomePage() {
  const { data: featured, isLoading: featuredLoading } = useFeaturedProducts(8)
  const { data: newArrivals, isLoading: newLoading } = useNewArrivals(4)
  const { data: collections, isLoading: collectionsLoading } = useCollections()

  return (
    <div className="min-h-screen">
      {/* Hero */}
      <HeroSection />

      {/* Featured Collections Grid */}
      {(collectionsLoading || (collections && collections.length > 0)) && (
        <section className="section container-xl">
          <motion.div
            initial="hidden"
            whileInView="visible"
            viewport={{ once: true }}
            variants={fadeUp}
            className="mb-10"
          >
            <h2 className="font-serif text-3xl font-semibold text-brand-950">
              Shop by Collection
            </h2>
          </motion.div>
          <div className="grid grid-cols-2 md:grid-cols-3 lg:grid-cols-4 gap-4">
            {collectionsLoading
              ? Array.from({ length: 4 }).map((_, i) => (
                  <div key={i} className="animate-pulse bg-brand-100 aspect-square" />
                ))
              : collections?.slice(0, 4).map(col => (
                  <CollectionCard key={col.id} collection={col} />
                ))}
          </div>
        </section>
      )}

      {/* New Arrivals */}
      <section className="section bg-brand-50">
        <div className="container-xl">
          <motion.div
            initial="hidden"
            whileInView="visible"
            viewport={{ once: true }}
            variants={fadeUp}
            className="flex items-end justify-between mb-10"
          >
            <h2 className="font-serif text-3xl font-semibold text-brand-950">New Arrivals</h2>
            <Link
              to="/collections/new-arrivals"
              className="flex items-center gap-1 text-sm text-brand-600 hover:text-brand-950 transition-colors"
            >
              View all <ArrowRight className="w-4 h-4" />
            </Link>
          </motion.div>
          <div className="grid grid-cols-2 md:grid-cols-4 gap-x-4 gap-y-8">
            {newLoading
              ? Array.from({ length: 4 }).map((_, i) => <ProductSkeleton key={i} />)
              : newArrivals?.slice(0, 4).map(p => <ProductCard key={p.id} product={p} />)}
          </div>
        </div>
      </section>

      {/* Editorial Campaign Banner */}
      <section className="section">
        <div className="container-xl">
          <div className="grid md:grid-cols-2 gap-0 overflow-hidden">
            <div className="bg-brand-950 p-12 lg:p-20 flex flex-col justify-center">
              <p className="text-xs uppercase tracking-widest text-brand-400 mb-6">Editorial</p>
              <h2 className="font-serif text-4xl font-semibold text-white mb-6 leading-tight">
                Built to last.
                <br />
                Worn to live.
              </h2>
              <p className="text-brand-400 leading-relaxed mb-8">
                We believe clothing should outlast trends. Every piece is made from
                materials chosen for longevity — not just the season.
              </p>
              <Link
                to="/about"
                className="self-start inline-flex items-center gap-2 text-white border-b border-white/30 pb-1 text-sm hover:border-white transition-colors"
              >
                Our story <ArrowRight className="w-4 h-4" />
              </Link>
            </div>
            <div className="bg-brand-100 aspect-square md:aspect-auto min-h-[300px]">
              {/* Editorial image — CMS-driven in production */}
              <div className="w-full h-full bg-gradient-to-br from-brand-200 to-brand-100" />
            </div>
          </div>
        </div>
      </section>

      {/* Featured Products */}
      {(featuredLoading || (featured && featured.length > 0)) && (
        <section className="section bg-brand-50">
          <div className="container-xl">
            <motion.div
              initial="hidden"
              whileInView="visible"
              viewport={{ once: true }}
              variants={fadeUp}
              className="flex items-end justify-between mb-10"
            >
              <h2 className="font-serif text-3xl font-semibold text-brand-950">Best Sellers</h2>
              <Link
                to="/collections/best-sellers"
                className="flex items-center gap-1 text-sm text-brand-600 hover:text-brand-950 transition-colors"
              >
                View all <ArrowRight className="w-4 h-4" />
              </Link>
            </motion.div>
            <div className="grid grid-cols-2 md:grid-cols-4 gap-x-4 gap-y-8">
              {featuredLoading
                ? Array.from({ length: 4 }).map((_, i) => <ProductSkeleton key={i} />)
                : featured?.slice(0, 4).map(p => <ProductCard key={p.id} product={p} />)}
            </div>
          </div>
        </section>
      )}

      {/* Newsletter */}
      <section className="section">
        <div className="container-lg text-center">
          <motion.div
            initial="hidden"
            whileInView="visible"
            viewport={{ once: true }}
            variants={fadeUp}
          >
            <p className="text-xs uppercase tracking-widest text-brand-400 mb-4">Stay in the loop</p>
            <h2 className="font-serif text-3xl font-semibold text-brand-950 mb-4">
              Join the community
            </h2>
            <p className="text-brand-500 mb-8 max-w-md mx-auto">
              Be first to know about new arrivals, exclusive offers, and style inspiration.
            </p>
            <form
              className="flex flex-col sm:flex-row gap-3 max-w-md mx-auto"
              onSubmit={e => {
                e.preventDefault()
                // Newsletter subscription handled in Phase 11
              }}
            >
              <input
                type="email"
                placeholder="Enter your email"
                className="input flex-1"
                aria-label="Email address for newsletter"
              />
              <button type="submit" className="btn-primary whitespace-nowrap">
                Subscribe
              </button>
            </form>
            <p className="mt-4 text-xs text-brand-400">
              No spam. Unsubscribe at any time.
            </p>
          </motion.div>
        </div>
      </section>
    </div>
  )
}
