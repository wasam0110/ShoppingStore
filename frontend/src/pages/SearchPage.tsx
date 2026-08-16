import { useSearchParams } from 'react-router-dom'
import { Link } from 'react-router-dom'
import { useSearchProducts } from '@/services/products'
import { formatPrice } from '@/utils'
import type { Product } from '@/types'

function ProductCard({ product }: { product: Product }) {
  const img = product.images?.find(i => i.is_primary)?.url ?? product.images?.[0]?.url
  return (
    <Link to={`/products/${product.slug}`} className="group">
      <div className="aspect-[3/4] bg-brand-50 overflow-hidden">
        {img ? <img src={img} alt={product.name} className="w-full h-full object-cover group-hover:scale-105 transition-transform duration-500" loading="lazy" /> : <div className="w-full h-full bg-brand-100" />}
      </div>
      <div className="mt-2">
        <p className="text-sm font-medium text-brand-950 truncate">{product.name}</p>
        <p className="text-sm text-brand-950 mt-0.5">{formatPrice(Number(product.price))}</p>
      </div>
    </Link>
  )
}

export default function SearchPage() {
  const [params, setParams] = useSearchParams()
  const q = params.get('q') ?? ''
  const { data, isLoading } = useSearchProducts({ q, page: 1, limit: 24 })
  const products = data?.items ?? []

  return (
    <div className="min-h-screen">
      <div className="border-b border-brand-100 py-8">
        <div className="container-xl">
          <div className="max-w-lg">
            <input
              type="search"
              defaultValue={q}
              placeholder="Search products…"
              className="input text-lg py-4"
              onKeyDown={e => {
                if (e.key === 'Enter') {
                  setParams({ q: (e.target as HTMLInputElement).value })
                }
              }}
              aria-label="Search products"
            />
          </div>
          {q && !isLoading && (
            <p className="text-brand-400 text-sm mt-3">
              {data?.pagination.total ?? 0} results for "{q}"
            </p>
          )}
        </div>
      </div>
      <div className="container-xl py-8">
        {!q ? (
          <p className="text-brand-400 py-20 text-center">Enter a search term above</p>
        ) : isLoading ? (
          <div className="grid grid-cols-2 md:grid-cols-4 gap-x-4 gap-y-8">
            {[1,2,3,4].map(i => <div key={i} className="animate-pulse"><div className="aspect-[3/4] bg-brand-100" /><div className="h-4 bg-brand-100 mt-2 w-3/4" /></div>)}
          </div>
        ) : products.length === 0 ? (
          <div className="text-center py-20">
            <p className="text-brand-400 text-lg">No results for "{q}"</p>
            <Link to="/shop" className="mt-4 inline-block text-sm text-brand-600 underline">Browse all products</Link>
          </div>
        ) : (
          <div className="grid grid-cols-2 md:grid-cols-4 gap-x-4 gap-y-8">
            {products.map(p => <ProductCard key={p.id} product={p} />)}
          </div>
        )}
      </div>
    </div>
  )
}
