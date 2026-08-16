import { useParams, Link } from 'react-router-dom'
import { useCollectionBySlug, useCollectionProducts } from '@/services/products'
import { formatPrice } from '@/utils'
import type { Product } from '@/types'

export default function CollectionPage() {
  const { slug } = useParams<{ slug: string }>()
  const { data: collection } = useCollectionBySlug(slug ?? '')
  const { data, isLoading } = useCollectionProducts(slug ?? '', 1)
  const products: Product[] = data?.items ?? []

  return (
    <div className="min-h-screen">
      <div className="border-b border-brand-100 py-8">
        <div className="container-xl">
          {collection?.image_url && (
            <div className="h-48 overflow-hidden mb-6 -mx-4 sm:mx-0">
              <img src={collection.image_url} alt="" className="w-full h-full object-cover" />
            </div>
          )}
          <h1 className="font-serif text-4xl font-semibold text-brand-950">{collection?.name ?? slug}</h1>
          {collection?.description && <p className="text-brand-500 mt-2">{collection.description}</p>}
        </div>
      </div>
      <div className="container-xl py-8">
        {isLoading ? (
          <div className="grid grid-cols-2 md:grid-cols-4 gap-x-4 gap-y-8">
            {[1,2,3,4].map(i=><div key={i} className="animate-pulse"><div className="aspect-[3/4] bg-brand-100"/></div>)}
          </div>
        ) : products.length === 0 ? (
          <div className="text-center py-20"><p className="text-brand-400">No products in this collection yet</p></div>
        ) : (
          <div className="grid grid-cols-2 md:grid-cols-4 gap-x-4 gap-y-8">
            {products.map(p => (
              <Link key={p.id} to={`/products/${p.slug}`} className="group">
                <div className="aspect-[3/4] bg-brand-50 overflow-hidden">
                  {p.images?.[0]?.url ? <img src={p.images[0].url} alt={p.name} className="w-full h-full object-cover group-hover:scale-105 transition-transform duration-500" loading="lazy"/> : <div className="w-full h-full bg-brand-100"/>}
                </div>
                <div className="mt-2">
                  <p className="text-sm font-medium text-brand-950 truncate">{p.name}</p>
                  <p className="text-sm text-brand-950 mt-0.5">{formatPrice(Number(p.price))}</p>
                </div>
              </Link>
            ))}
          </div>
        )}
      </div>
    </div>
  )
}
