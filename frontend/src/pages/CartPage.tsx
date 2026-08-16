import { Link } from 'react-router-dom'
import { Trash2, ShoppingBag } from 'lucide-react'
import { useCart } from '@/context/CartContext'
import { formatPrice } from '@/utils'

export default function CartPage() {
  const { cart, isLoading, removeItem, updateQuantity } = useCart()

  if (isLoading) {
    return <div className="container-lg py-16"><div className="animate-pulse space-y-4">{[1,2].map(i=><div key={i} className="h-24 bg-brand-100 rounded"/>)}</div></div>
  }

  const items = cart?.items ?? []

  return (
    <div className="min-h-screen bg-brand-50">
      <div className="container-lg py-10">
        <h1 className="font-serif text-3xl font-semibold text-brand-950 mb-8">
          Shopping bag <span className="text-brand-400 text-xl">({cart?.item_count ?? 0})</span>
        </h1>

        {items.length === 0 ? (
          <div className="bg-white p-16 text-center">
            <ShoppingBag className="w-12 h-12 text-brand-200 mx-auto mb-4" />
            <p className="text-brand-500">Your bag is empty</p>
            <Link to="/shop" className="mt-4 inline-block btn-primary px-8 py-3">Continue shopping</Link>
          </div>
        ) : (
          <div className="grid lg:grid-cols-3 gap-8">
            <div className="lg:col-span-2 bg-white">
              {items.map((item, i) => (
                <div key={item.id} className={`flex gap-4 p-5 ${i < items.length - 1 ? 'border-b border-brand-100' : ''}`}>
                  <div className="w-20 h-24 bg-brand-50 shrink-0 overflow-hidden">
                    {item.product?.images?.[0]?.url && (
                      <img src={item.product.images[0].url} alt="" className="w-full h-full object-cover" />
                    )}
                  </div>
                  <div className="flex-1 min-w-0">
                    <div className="flex justify-between">
                      <div>
                        <p className="font-medium text-brand-950 text-sm truncate">{item.product?.name ?? 'Product'}</p>
                        <p className="text-xs text-brand-400 mt-1">{item.variant?.size} · {item.variant?.color}</p>
                      </div>
                      <button onClick={() => removeItem(item.id)} className="text-brand-300 hover:text-red-500 ml-4" aria-label="Remove">
                        <Trash2 className="w-4 h-4" />
                      </button>
                    </div>
                    <div className="flex items-center justify-between mt-3">
                      <div className="flex items-center border border-brand-200">
                        <button onClick={() => updateQuantity(item.id, Math.max(1, item.quantity - 1))} className="w-8 h-8 flex items-center justify-center text-brand-600 hover:text-brand-950 text-sm">−</button>
                        <span className="w-8 text-center text-sm">{item.quantity}</span>
                        <button onClick={() => updateQuantity(item.id, item.quantity + 1)} className="w-8 h-8 flex items-center justify-center text-brand-600 hover:text-brand-950 text-sm">+</button>
                      </div>
                      <p className="font-medium text-brand-950 text-sm">{formatPrice(Number(item.unit_price) * item.quantity)}</p>
                    </div>
                  </div>
                </div>
              ))}
            </div>

            <div className="bg-white p-6 h-fit">
              <h2 className="font-medium text-brand-950 mb-4">Order summary</h2>
              <div className="space-y-2 mb-4">
                <div className="flex justify-between text-sm">
                  <span className="text-brand-500">Subtotal</span>
                  <span>{formatPrice(cart?.subtotal ?? 0)}</span>
                </div>
                <div className="flex justify-between text-sm">
                  <span className="text-brand-500">Shipping</span>
                  <span className="text-brand-400">Calculated at checkout</span>
                </div>
              </div>
              <div className="border-t border-brand-100 pt-3 flex justify-between font-medium text-brand-950 mb-5">
                <span>Total</span>
                <span>{formatPrice(cart?.subtotal ?? 0)}</span>
              </div>
              <Link to="/checkout" className="block btn-primary w-full py-3.5 text-center text-sm">
                Proceed to checkout
              </Link>
              <Link to="/shop" className="block mt-3 text-center text-xs text-brand-500 hover:text-brand-950 underline">
                Continue shopping
              </Link>
            </div>
          </div>
        )}
      </div>
    </div>
  )
}
