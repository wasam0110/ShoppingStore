/**
 * Shop page — browsable product listing with filters and sort.
 */

import { useSearchParams, Link } from 'react-router-dom'
import { SlidersHorizontal } from 'lucide-react'
import { useProducts, useCategories } from '@/services/products'
import { formatPrice, discountPercent, cn } from '@/utils'
import type { Product } from '@/types'

const SIZES = ['XS', 'S', 'M', 'L', 'XL', 'XXL']
const SORT_OPTIONS = [
  { value: 'newest', label: 'Newest' },
  { value: 'price_asc', label: 'Price: Low to High' },
  { value: 'price_desc', label: 'Price: High to Low' },
  { value: 'popular', label: 'Most Popular' },
] as const

type SortValue = (typeof SORT_OPTIONS)[number]['value']

function ProductCard({ product }: { product: Product }) {
  const img = product.images?.find(i => i.is_primary)?.url ?? product.images?.[0]?.url
  const hasDiscount =
    product.compare_at_price && Number(product.compare_at_price) > Number(product.price)

  return (
    <Link to={`/products/${product.slug}`} className="group">
      <div className="relative overflow-hidden bg-brand-50 aspect-[3/4]">
        {img ? (
          <img
            src={img}
            alt={product.name}
            className="w-full h-full object-cover transition-transform duration-500 group-hover:scale-105"
            loading="lazy"
          />
        ) : (
          <div className="w-full h-full bg-brand-100 flex items-center justify-center">
            <span className="text-brand-300 text-xs">No image</span>
          </div>
        )}
        {hasDiscount && (
          <span className="absolute top-2 left-2 bg-white text-brand-950 text-xs px-2 py-0.5 font-medium">
            -{discountPercent(Number(product.price), Number(product.compare_at_price))}%
          </span>
        )}
      </div>
      <div className="mt-3">
        <p className="text-sm font-medium text-brand-950 truncate">{product.name}</p>
        <div className="flex items-center gap-2 mt-1">
          <span className="text-sm text-brand-950">{formatPrice(Number(product.price))}</span>
          {hasDiscount && (
            <span className="text-xs text-brand-400 line-through">
              {formatPrice(Number(product.compare_at_price))}
            </span>
          )}
        </div>
        {/* Show variant sizes from the variants array */}
        {product.variants && product.variants.length > 0 && (
          <div className="flex gap-1 mt-2 flex-wrap">
            {[...new Set(product.variants.filter(v => v.is_active).map(v => v.size))]
              .slice(0, 4)
              .map(size => (
                <span
                  key={size}
                  className="text-xs text-brand-400 border border-brand-200 px-1.5 py-0.5"
                >
                  {size}
                </span>
              ))}
          </div>
        )}
      </div>
    </Link>
  )
}

function Skeleton() {
  return (
    <div className="animate-pulse">
      <div className="bg-brand-100 aspect-[3/4]" />
      <div className="mt-3 space-y-2">
        <div className="h-4 bg-brand-100 rounded w-3/4" />
        <div className="h-3 bg-brand-100 rounded w-1/3" />
      </div>
    </div>
  )
}

export default function ShopPage() {
  const [searchParams, setSearchParams] = useSearchParams()

  const sort = (searchParams.get('sort') ?? 'newest') as SortValue
  const page = Number(searchParams.get('page') ?? '1')
  const categoryParam = searchParams.get('category') ?? undefined
  const selectedSizes = searchParams.getAll('size')

  const { data, isLoading } = useProducts({
    sort,
    page,
    limit: 24,
    category: categoryParam,
    size: selectedSizes.length ? selectedSizes : undefined,
  })

  const { data: categories } = useCategories()

  const updateParam = (key: string, value: string | null) => {
    const next = new URLSearchParams(searchParams)
    if (value) next.set(key, value)
    else next.delete(key)
    next.delete('page')
    setSearchParams(next)
  }

  const toggleSize = (size: string) => {
    const next = new URLSearchParams(searchParams)
    const sizes = next.getAll('size')
    next.delete('size')
    if (sizes.includes(size)) {
      sizes.filter(s => s !== size).forEach(s => next.append('size', s))
    } else {
      ;[...sizes, size].forEach(s => next.append('size', s))
    }
    next.delete('page')
    setSearchParams(next)
  }

  const products = data?.items ?? []
  const pagination = data?.pagination

  return (
    <div className="min-h-screen">
      {/* Header */}
      <div className="border-b border-brand-100 py-8">
        <div className="container-xl">
          <h1 className="font-serif text-4xl font-semibold text-brand-950">All Products</h1>
          {pagination && (
            <p className="text-brand-400 text-sm mt-2">{pagination.total} products</p>
          )}
        </div>
      </div>

      <div className="container-xl py-8">
        <div className="flex gap-8">
          {/* Sidebar Filters */}
          <aside className="w-56 shrink-0 hidden lg:block">
            <div className="space-y-8 sticky top-24">
              {/* Category Filter */}
              {categories && categories.length > 0 && (
                <div>
                  <h3 className="text-xs uppercase tracking-widest text-brand-700 mb-4">
                    Category
                  </h3>
                  <div className="space-y-2">
                    <button
                      onClick={() => updateParam('category', null)}
                      className={cn(
                        'block w-full text-left text-sm py-1',
                        !categoryParam
                          ? 'text-brand-950 font-medium'
                          : 'text-brand-500 hover:text-brand-950',
                      )}
                    >
                      All
                    </button>
                    {categories.map(cat => (
                      <button
                        key={cat.id}
                        onClick={() => updateParam('category', cat.slug)}
                        className={cn(
                          'block w-full text-left text-sm py-1',
                          categoryParam === cat.slug
                            ? 'text-brand-950 font-medium'
                            : 'text-brand-500 hover:text-brand-950',
                        )}
                      >
                        {cat.name}
                      </button>
                    ))}
                  </div>
                </div>
              )}

              {/* Size Filter */}
              <div>
                <h3 className="text-xs uppercase tracking-widest text-brand-700 mb-4">Size</h3>
                <div className="flex flex-wrap gap-2">
                  {SIZES.map(size => (
                    <button
                      key={size}
                      onClick={() => toggleSize(size)}
                      className={cn(
                        'w-10 h-10 text-xs border transition-colors',
                        selectedSizes.includes(size)
                          ? 'border-brand-950 bg-brand-950 text-white'
                          : 'border-brand-200 text-brand-700 hover:border-brand-950',
                      )}
                      aria-pressed={selectedSizes.includes(size)}
                      aria-label={`Filter by size ${size}`}
                    >
                      {size}
                    </button>
                  ))}
                </div>
              </div>
            </div>
          </aside>

          {/* Main Content */}
          <div className="flex-1 min-w-0">
            {/* Toolbar */}
            <div className="flex items-center justify-between mb-6">
              <button
                className="lg:hidden flex items-center gap-2 text-sm text-brand-700 border border-brand-200 px-4 py-2"
                aria-label="Open filters"
              >
                <SlidersHorizontal className="w-4 h-4" />
                Filters
              </button>
              <div className="flex items-center gap-2 ml-auto">
                <span className="text-xs text-brand-400 hidden sm:block">Sort by</span>
                <select
                  value={sort}
                  onChange={e => updateParam('sort', e.target.value)}
                  className="text-sm border border-brand-200 px-3 py-2 bg-white text-brand-950 focus:outline-none focus:ring-1 focus:ring-brand-950"
                  aria-label="Sort products"
                >
                  {SORT_OPTIONS.map(opt => (
                    <option key={opt.value} value={opt.value}>
                      {opt.label}
                    </option>
                  ))}
                </select>
              </div>
            </div>

            {/* Product Grid */}
            {isLoading ? (
              <div className="grid grid-cols-2 md:grid-cols-3 gap-x-4 gap-y-10">
                {Array.from({ length: 12 }).map((_, i) => (
                  <Skeleton key={i} />
                ))}
              </div>
            ) : products.length === 0 ? (
              <div className="text-center py-20">
                <p className="text-brand-400 text-lg">No products found</p>
                <button
                  onClick={() => setSearchParams({})}
                  className="mt-4 text-sm text-brand-600 underline"
                >
                  Clear filters
                </button>
              </div>
            ) : (
              <div className="grid grid-cols-2 md:grid-cols-3 gap-x-4 gap-y-10">
                {products.map(p => (
                  <ProductCard key={p.id} product={p} />
                ))}
              </div>
            )}

            {/* Pagination */}
            {pagination && pagination.total_pages > 1 && (
              <div className="flex items-center justify-center gap-2 mt-12">
                {Array.from({ length: pagination.total_pages }, (_, i) => i + 1).map(p => (
                  <button
                    key={p}
                    onClick={() => updateParam('page', String(p))}
                    className={cn(
                      'w-9 h-9 text-sm border transition-colors',
                      page === p
                        ? 'border-brand-950 bg-brand-950 text-white'
                        : 'border-brand-200 text-brand-700 hover:border-brand-950',
                    )}
                    aria-label={`Page ${p}`}
                    aria-current={page === p ? 'page' : undefined}
                  >
                    {p}
                  </button>
                ))}
              </div>
            )}
          </div>
        </div>
      </div>
    </div>
  )
}
