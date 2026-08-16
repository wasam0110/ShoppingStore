import { Link } from 'react-router-dom'
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query'
import { Heart, X } from 'lucide-react'
import { apiClient } from '@/lib/api-client'
import { formatPrice, cn } from '@/utils'

interface WishlistItem {
  id: string
  product_id: string
  product_name: string
  product_slug: string
  product_image: string | null
  price: number
  compare_at_price: number | null
  available: boolean
}

function useWishlist() {
  return useQuery<WishlistItem[]>({
    queryKey: ['wishlist'],
    queryFn: async () => {
      const { data } = await apiClient.get('/api/v1/wishlist')
      return data.data ?? []
    },
  })
}

export default function AccountWishlist() {
  const { data: items = [], isLoading } = useWishlist()
  const queryClient = useQueryClient()

  const removeMutation = useMutation({
    mutationFn: (productId: string) =>
      apiClient.delete(`/api/v1/wishlist/items/${productId}`),
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ['wishlist'] }),
  })

  return (
    <div>
      <h1 className="font-serif text-2xl font-semibold text-brand-950 mb-6">
        Wishlist <span className="text-brand-400 font-normal text-lg">({items.length})</span>
      </h1>

      {isLoading ? (
        <div className="grid grid-cols-2 md:grid-cols-3 gap-4">
          {[1, 2, 3].map(i => (
            <div key={i} className="animate-pulse">
              <div className="aspect-[3/4] bg-brand-100" />
              <div className="mt-2 space-y-2">
                <div className="h-4 bg-brand-100 rounded w-3/4" />
                <div className="h-3 bg-brand-100 rounded w-1/3" />
              </div>
            </div>
          ))}
        </div>
      ) : items.length === 0 ? (
        <div className="border border-brand-100 p-12 text-center">
          <Heart className="w-10 h-10 text-brand-200 mx-auto mb-4" />
          <p className="text-brand-500">Your wishlist is empty</p>
          <Link to="/shop" className="mt-3 inline-block btn-primary px-6 py-2.5 text-sm">
            Explore products
          </Link>
        </div>
      ) : (
        <div className="grid grid-cols-2 md:grid-cols-3 gap-4">
          {items.map(item => {
            const hasDiscount = item.compare_at_price && Number(item.compare_at_price) > Number(item.price)
            return (
              <div key={item.id} className="group relative">
                <button
                  onClick={() => removeMutation.mutate(item.product_id)}
                  className="absolute top-2 right-2 z-10 w-7 h-7 bg-white border border-brand-200 flex items-center justify-center opacity-0 group-hover:opacity-100 transition-opacity hover:bg-red-50 hover:border-red-300"
                  aria-label={`Remove ${item.product_name} from wishlist`}
                >
                  <X className="w-3.5 h-3.5 text-brand-500" />
                </button>

                <Link to={`/products/${item.product_slug}`}>
                  <div className="relative overflow-hidden aspect-[3/4] bg-brand-50">
                    {item.product_image ? (
                      <img
                        src={item.product_image}
                        alt={item.product_name}
                        className="w-full h-full object-cover transition-transform duration-500 group-hover:scale-105"
                        loading="lazy"
                      />
                    ) : (
                      <div className="w-full h-full flex items-center justify-center">
                        <span className="text-brand-300 text-xs">No image</span>
                      </div>
                    )}
                    {!item.available && (
                      <div className="absolute inset-0 bg-white/60 flex items-center justify-center">
                        <span className="text-xs font-medium text-brand-500 bg-white px-2 py-1">Out of stock</span>
                      </div>
                    )}
                  </div>
                  <div className="mt-2">
                    <p className="text-sm font-medium text-brand-950 truncate">{item.product_name}</p>
                    <div className="flex items-center gap-2 mt-0.5">
                      <span className={cn('text-sm', !item.available && 'text-brand-400')}>
                        {formatPrice(Number(item.price))}
                      </span>
                      {hasDiscount && (
                        <span className="text-xs text-brand-400 line-through">
                          {formatPrice(Number(item.compare_at_price))}
                        </span>
                      )}
                    </div>
                  </div>
                </Link>
              </div>
            )
          })}
        </div>
      )}
    </div>
  )
}
