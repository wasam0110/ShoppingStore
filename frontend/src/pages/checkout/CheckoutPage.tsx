/**
 * Checkout page — address form, coupon, order summary.
 * Backend calculates all totals server-side.
 */

import { useNavigate } from 'react-router-dom'
import { useForm } from 'react-hook-form'
import { zodResolver } from '@hookform/resolvers/zod'
import { z } from 'zod'
import { useState } from 'react'
import { useCart } from '@/context/CartContext'
import { apiClient } from '@/lib/api-client'
import { formatPrice, cn } from '@/utils'
import { Link } from 'react-router-dom'

const addressSchema = z.object({
  full_name: z.string().min(2, 'Required'),
  address_line_1: z.string().min(3, 'Required'),
  address_line_2: z.string().optional(),
  city: z.string().min(2, 'Required'),
  state: z.string().optional(),
  postal_code: z.string().min(3, 'Required'),
  country: z.string().length(2, 'Use 2-letter code e.g. US'),
  phone: z.string().optional(),
})

const checkoutSchema = z.object({
  shipping: addressSchema,
  coupon_code: z.string().optional(),
})

type CheckoutForm = z.infer<typeof checkoutSchema>

export default function CheckoutPage() {
  const { cart } = useCart()
  const navigate = useNavigate()
  const [serverError, setServerError] = useState<string | null>(null)

  const {
    register,
    handleSubmit,
    formState: { errors, isSubmitting },
  } = useForm<CheckoutForm>({
    resolver: zodResolver(checkoutSchema),
  })

  if (!cart || cart.item_count === 0) {
    return (
      <div className="container-lg py-20 text-center">
        <h1 className="font-serif text-3xl text-brand-950 mb-4">Your cart is empty</h1>
        <Link to="/shop" className="btn-primary px-8 py-3 inline-block">Continue shopping</Link>
      </div>
    )
  }

  const onSubmit = async (data: CheckoutForm) => {
    setServerError(null)
    try {
      const idempotencyKey = `checkout-${Date.now()}-${Math.random().toString(36).slice(2)}`
      const response = await apiClient.post('/api/v1/checkout', {
        shipping_address: {
          ...data.shipping,
          address_line_2: data.shipping.address_line_2 ?? null,
          state: data.shipping.state ?? null,
          phone: data.shipping.phone ?? null,
          country: data.shipping.country.toUpperCase(),
        },
        billing_address: null,
        coupon_code: data.coupon_code?.trim() || null,
        idempotency_key: idempotencyKey,
      })
      const result = response.data.data
      navigate(`/checkout/success?order=${result.order_id}`, { replace: true })
    } catch (err: unknown) {
      setServerError(err instanceof Error ? err.message : 'Checkout failed. Please try again.')
    }
  }

  return (
    <div className="min-h-screen bg-brand-50">
      <div className="container-lg py-10">
        <h1 className="font-serif text-3xl font-semibold text-brand-950 mb-8">Checkout</h1>

        <div className="grid lg:grid-cols-5 gap-8">
          {/* Form */}
          <div className="lg:col-span-3">
            <form onSubmit={handleSubmit(onSubmit)} className="space-y-5" noValidate>
              {serverError && (
                <div className="px-4 py-3 bg-red-50 border border-red-200 text-sm text-red-600">
                  {serverError}
                </div>
              )}

              <div className="bg-white p-6">
                <h2 className="font-medium text-brand-950 mb-4">Shipping address</h2>
                <div className="space-y-4">
                  <div>
                    <label className="label">Full name</label>
                    <input className={cn('input', errors.shipping?.full_name && 'border-red-400')} {...register('shipping.full_name')} />
                    {errors.shipping?.full_name && <p className="mt-1 text-xs text-red-500">{errors.shipping.full_name.message}</p>}
                  </div>
                  <div>
                    <label className="label">Address</label>
                    <input className={cn('input', errors.shipping?.address_line_1 && 'border-red-400')} {...register('shipping.address_line_1')} />
                    {errors.shipping?.address_line_1 && <p className="mt-1 text-xs text-red-500">{errors.shipping.address_line_1.message}</p>}
                  </div>
                  <div>
                    <label className="label">Apt / Suite <span className="text-brand-400 font-normal">(optional)</span></label>
                    <input className="input" {...register('shipping.address_line_2')} />
                  </div>
                  <div className="grid grid-cols-2 gap-4">
                    <div>
                      <label className="label">City</label>
                      <input className={cn('input', errors.shipping?.city && 'border-red-400')} {...register('shipping.city')} />
                    </div>
                    <div>
                      <label className="label">State / Province</label>
                      <input className="input" {...register('shipping.state')} />
                    </div>
                  </div>
                  <div className="grid grid-cols-2 gap-4">
                    <div>
                      <label className="label">Postal code</label>
                      <input className={cn('input', errors.shipping?.postal_code && 'border-red-400')} {...register('shipping.postal_code')} />
                    </div>
                    <div>
                      <label className="label">Country (2-letter)</label>
                      <input placeholder="US" className={cn('input uppercase', errors.shipping?.country && 'border-red-400')} {...register('shipping.country')} />
                      {errors.shipping?.country && <p className="mt-1 text-xs text-red-500">{errors.shipping.country.message}</p>}
                    </div>
                  </div>
                  <div>
                    <label className="label">Phone <span className="text-brand-400 font-normal">(optional)</span></label>
                    <input type="tel" className="input" {...register('shipping.phone')} />
                  </div>
                </div>
              </div>

              <div className="bg-white p-6">
                <h2 className="font-medium text-brand-950 mb-3">Coupon code</h2>
                <div className="flex gap-3">
                  <input className="input flex-1 uppercase placeholder:normal-case" placeholder="Enter code" {...register('coupon_code')} />
                  <button type="button" className="btn-secondary px-4 text-sm">Apply</button>
                </div>
              </div>

              <div className="bg-white p-6">
                <h2 className="font-medium text-brand-950 mb-2">Payment</h2>
                <p className="text-sm text-brand-500 mb-3">Card details collected securely by Stripe after order placement.</p>
                <p className="text-xs text-brand-400">🔒 We never store card numbers or CVV.</p>
              </div>

              <button type="submit" disabled={isSubmitting} className="w-full btn-primary py-4 text-base">
                {isSubmitting ? 'Processing…' : `Place order — ${formatPrice(cart.subtotal)}`}
              </button>
            </form>
          </div>

          {/* Order summary */}
          <div className="lg:col-span-2">
            <div className="bg-white p-6 sticky top-24">
              <h2 className="font-medium text-brand-950 mb-4">Order summary</h2>
              <div className="space-y-3 mb-5">
                {cart.items.map(item => (
                  <div key={item.id} className="flex gap-3 text-sm">
                    <div className="w-12 h-12 bg-brand-50 shrink-0" />
                    <div className="flex-1 min-w-0">
                      <p className="font-medium text-brand-950 truncate">{item.product_id}</p>
                      <p className="text-xs text-brand-400">Qty {item.quantity}</p>
                    </div>
                    <p className="text-brand-950 shrink-0">{formatPrice(Number(item.unit_price) * item.quantity)}</p>
                  </div>
                ))}
              </div>
              <div className="border-t border-brand-100 pt-4 space-y-2 text-sm">
                <div className="flex justify-between"><span className="text-brand-500">Subtotal</span><span>{formatPrice(cart.subtotal)}</span></div>
                <div className="flex justify-between"><span className="text-brand-500">Shipping</span><span className="text-brand-400">Calculated</span></div>
                <div className="flex justify-between font-medium text-brand-950 border-t border-brand-100 pt-2">
                  <span>Total</span><span>{formatPrice(cart.subtotal)}</span>
                </div>
              </div>
            </div>
          </div>
        </div>
      </div>
    </div>
  )
}
