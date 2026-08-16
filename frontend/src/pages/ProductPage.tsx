/**
 * Product detail page.
 * Image gallery, variant selection (size/color), add to cart, wishlist, reviews.
 */

import { useState } from 'react'
import { useParams, Link } from 'react-router-dom'
import { Heart, ShoppingBag, ChevronDown, ChevronUp, Star, Truck, RotateCcw } from 'lucide-react'
import { motion, AnimatePresence } from 'framer-motion'
import { useProductBySlug } from '@/services/products'
import { useCart } from '@/context/CartContext'
import { useAuth } from '@/context/AuthContext'
import { formatPrice, discountPercent, cn } from '@/utils'
import type { ProductVariant } from '@/types'

// ===========================
// Image Gallery
// ===========================

function ImageGallery({ images }: { images: Array<{ url: string; alt_text: string | null; is_primary: boolean }> }) {
  const sorted = [...images].sort((a, b) => (b.is_primary ? 1 : 0) - (a.is_primary ? 1 : 0))
  const [active, setActive] = useState(0)

  if (images.length === 0) {
    return (
      <div className="aspect-[3/4] bg-brand-100 flex items-center justify-center">
        <span className="text-brand-300">No image available</span>
      </div>
    )
  }

  return (
    <div className="flex gap-4">
      {/* Thumbnails */}
      {sorted.length > 1 && (
        <div className="hidden md:flex flex-col gap-3 w-20 shrink-0">
          {sorted.map((img, i) => (
            <button
              key={i}
              onClick={() => setActive(i)}
              className={cn(
                'aspect-square overflow-hidden border-2 transition-colors',
                active === i ? 'border-brand-950' : 'border-transparent hover:border-brand-200',
              )}
              aria-label={`View image ${i + 1}`}
            >
              <img src={img.url} alt={img.alt_text ?? ''} className="w-full h-full object-cover" />
            </button>
          ))}
        </div>
      )}

      {/* Main Image */}
      <div className="flex-1 aspect-[3/4] overflow-hidden bg-brand-50">
        <AnimatePresence mode="wait">
          <motion.img
            key={active}
            src={sorted[active]?.url}
            alt={sorted[active]?.alt_text ?? ''}
            className="w-full h-full object-cover"
            initial={{ opacity: 0 }}
            animate={{ opacity: 1 }}
            exit={{ opacity: 0 }}
            transition={{ duration: 0.2 }}
          />
        </AnimatePresence>
      </div>
    </div>
  )
}

// ===========================
// Accordion
// ===========================

function Accordion({ title, children }: { title: string; children: React.ReactNode }) {
  const [open, setOpen] = useState(false)
  return (
    <div className="border-t border-brand-100">
      <button
        onClick={() => setOpen(o => !o)}
        className="flex items-center justify-between w-full py-4 text-sm font-medium text-brand-950"
        aria-expanded={open}
      >
        {title}
        {open ? <ChevronUp className="w-4 h-4" /> : <ChevronDown className="w-4 h-4" />}
      </button>
      <AnimatePresence>
        {open && (
          <motion.div
            initial={{ height: 0, opacity: 0 }}
            animate={{ height: 'auto', opacity: 1 }}
            exit={{ height: 0, opacity: 0 }}
            transition={{ duration: 0.2 }}
            className="overflow-hidden"
          >
            <div className="pb-4 text-sm text-brand-600 leading-relaxed">{children}</div>
          </motion.div>
        )}
      </AnimatePresence>
    </div>
  )
}

// ===========================
// Star Rating
// ===========================

function StarRating({ rating, count }: { rating: number | null; count: number }) {
  if (!rating) return null
  return (
    <div className="flex items-center gap-2">
      <div className="flex items-center gap-0.5">
        {Array.from({ length: 5 }, (_, i) => (
          <Star
            key={i}
            className={cn(
              'w-4 h-4',
              i < Math.round(rating) ? 'fill-brand-950 text-brand-950' : 'text-brand-200',
            )}
          />
        ))}
      </div>
      <span className="text-sm text-brand-500">({count} reviews)</span>
    </div>
  )
}

// ===========================
// Main Product Page
// ===========================

export default function ProductPage() {
  const { slug } = useParams<{ slug: string }>()
  const { data: product, isLoading, error } = useProductBySlug(slug ?? '')
  const { addItem } = useCart()
  const { isAuthenticated: _isAuthenticated } = useAuth()

  const [selectedColor, setSelectedColor] = useState<string | null>(null)
  const [selectedSize, setSelectedSize] = useState<string | null>(null)
  const [quantity, setQuantity] = useState(1)
  const [addingToCart, setAddingToCart] = useState(false)
  const [addedToWishlist, setAddedToWishlist] = useState(false)
  const [notification, setNotification] = useState<string | null>(null)

  if (isLoading) {
    return (
      <div className="container-xl py-16">
        <div className="grid md:grid-cols-2 gap-12 animate-pulse">
          <div className="aspect-[3/4] bg-brand-100" />
          <div className="space-y-4 py-4">
            <div className="h-8 bg-brand-100 rounded w-2/3" />
            <div className="h-6 bg-brand-100 rounded w-1/3" />
            <div className="h-4 bg-brand-100 rounded w-full mt-8" />
            <div className="h-4 bg-brand-100 rounded w-3/4" />
          </div>
        </div>
      </div>
    )
  }

  if (error || !product) {
    return (
      <div className="container-xl py-20 text-center">
        <h1 className="font-serif text-3xl text-brand-950 mb-4">Product not found</h1>
        <Link to="/shop" className="text-sm text-brand-600 underline">Back to shop</Link>
      </div>
    )
  }

  // Derive available colors and sizes
  const activeVariants = product.variants.filter(v => v.is_active)
  const colors = [...new Set(activeVariants.map(v => v.color))]
  const sizesForColor = selectedColor
    ? activeVariants.filter(v => v.color === selectedColor).map(v => v.size)
    : [...new Set(activeVariants.map(v => v.size))]

  const selectedVariant: ProductVariant | null =
    activeVariants.find(
      v => v.color === selectedColor && v.size === selectedSize
    ) ?? null

  const inStock = selectedVariant
    ? selectedVariant.available_quantity > 0
    : activeVariants.some(v => v.available_quantity > 0)

  const isLowStock =
    selectedVariant &&
    selectedVariant.available_quantity > 0 &&
    selectedVariant.available_quantity <= selectedVariant.low_stock_threshold

  const displayPrice = selectedVariant
    ? Number(selectedVariant.price)
    : Number(product.price)

  const displayCompare = selectedVariant?.compare_at_price
    ? Number(selectedVariant.compare_at_price)
    : product.compare_at_price
      ? Number(product.compare_at_price)
      : null

  const hasDiscount = displayCompare && displayCompare > displayPrice
  const discount = hasDiscount ? discountPercent(displayPrice, displayCompare!) : 0

  const handleAddToCart = async () => {
    if (!selectedVariant) {
      setNotification('Please select a size and color')
      setTimeout(() => setNotification(null), 3000)
      return
    }
    if (selectedVariant.available_quantity < quantity) {
      setNotification(`Only ${selectedVariant.available_quantity} available`)
      setTimeout(() => setNotification(null), 3000)
      return
    }
    setAddingToCart(true)
    try {
      await addItem(product.id, selectedVariant.id, quantity)
      setNotification('Added to bag')
    } catch {
      setNotification('Failed to add to bag')
    } finally {
      setAddingToCart(false)
      setTimeout(() => setNotification(null), 2000)
    }
  }

  return (
    <div className="min-h-screen">
      {/* Breadcrumb */}
      <nav className="border-b border-brand-100 py-3" aria-label="Breadcrumb">
        <div className="container-xl flex items-center gap-2 text-xs text-brand-400">
          <Link to="/" className="hover:text-brand-950">Home</Link>
          <span>/</span>
          <Link to="/shop" className="hover:text-brand-950">Shop</Link>
          {product.category && (
            <>
              <span>/</span>
              <Link to={`/categories/${product.category.slug}`} className="hover:text-brand-950">
                {product.category.name}
              </Link>
            </>
          )}
          <span>/</span>
          <span className="text-brand-700 truncate max-w-32">{product.name}</span>
        </div>
      </nav>

      <div className="container-xl py-10">
        <div className="grid md:grid-cols-2 gap-10 lg:gap-16">
          {/* Left: Images */}
          <div>
            <ImageGallery images={product.images ?? []} />
          </div>

          {/* Right: Product Info */}
          <div className="lg:py-4">
            {/* Title + Rating */}
            <div className="mb-4">
              {product.category && (
                <Link
                  to={`/categories/${product.category.slug}`}
                  className="text-xs uppercase tracking-widest text-brand-400 hover:text-brand-950 transition-colors"
                >
                  {product.category.name}
                </Link>
              )}
              <h1 className="font-serif text-3xl font-semibold text-brand-950 mt-1">
                {product.name}
              </h1>
              {product.average_rating && (
                <div className="mt-2">
                  <StarRating rating={product.average_rating} count={product.review_count} />
                </div>
              )}
            </div>

            {/* Price */}
            <div className="flex items-baseline gap-3 mb-6">
              <span className="text-2xl font-medium text-brand-950">
                {formatPrice(displayPrice)}
              </span>
              {hasDiscount && (
                <>
                  <span className="text-lg text-brand-400 line-through">
                    {formatPrice(displayCompare!)}
                  </span>
                  <span className="text-sm font-medium text-red-600">-{discount}%</span>
                </>
              )}
            </div>

            {/* Short description */}
            {product.short_description && (
              <p className="text-brand-600 text-sm leading-relaxed mb-6">
                {product.short_description}
              </p>
            )}

            {/* Color Selection */}
            {colors.length > 0 && (
              <div className="mb-5">
                <div className="flex items-center justify-between mb-2">
                  <span className="text-xs uppercase tracking-wider text-brand-700 font-medium">
                    Color
                  </span>
                  {selectedColor && (
                    <span className="text-xs text-brand-500">{selectedColor}</span>
                  )}
                </div>
                <div className="flex gap-2 flex-wrap">
                  {colors.map(color => {
                    const variant = activeVariants.find(v => v.color === color)
                    return (
                      <button
                        key={color}
                        onClick={() => {
                          setSelectedColor(color)
                          setSelectedSize(null)
                        }}
                        className={cn(
                          'w-8 h-8 rounded-full border-2 transition-all',
                          selectedColor === color
                            ? 'border-brand-950 scale-110'
                            : 'border-transparent hover:border-brand-300',
                        )}
                        style={{ backgroundColor: variant?.color_hex ?? '#888' }}
                        aria-label={`Select color: ${color}`}
                        aria-pressed={selectedColor === color}
                        title={color}
                      />
                    )
                  })}
                </div>
              </div>
            )}

            {/* Size Selection */}
            <div className="mb-5">
              <div className="flex items-center justify-between mb-2">
                <span className="text-xs uppercase tracking-wider text-brand-700 font-medium">Size</span>
                <Link to="/size-guide" className="text-xs text-brand-400 underline hover:text-brand-700">
                  Size guide
                </Link>
              </div>
              <div className="flex gap-2 flex-wrap">
                {sizesForColor.map(size => {
                  const variant = activeVariants.find(
                    v => v.size === size && (!selectedColor || v.color === selectedColor)
                  )
                  const outOfStock = !variant || variant.available_quantity === 0
                  return (
                    <button
                      key={size}
                      onClick={() => !outOfStock && setSelectedSize(size)}
                      disabled={outOfStock}
                      className={cn(
                        'min-w-[44px] h-11 px-3 text-sm border transition-colors',
                        outOfStock
                          ? 'border-brand-100 text-brand-300 cursor-not-allowed line-through'
                          : selectedSize === size
                            ? 'border-brand-950 bg-brand-950 text-white'
                            : 'border-brand-200 text-brand-700 hover:border-brand-950',
                      )}
                      aria-pressed={selectedSize === size}
                      aria-label={`Size ${size}${outOfStock ? ' — out of stock' : ''}`}
                    >
                      {size}
                    </button>
                  )
                })}
              </div>
            </div>

            {/* Stock status */}
            {selectedVariant && (
              <p className={cn(
                'text-xs mb-4',
                isLowStock ? 'text-amber-600' : 'text-green-600'
              )}>
                {isLowStock
                  ? `Only ${selectedVariant.available_quantity} left — order soon`
                  : 'In stock'}
              </p>
            )}

            {/* Quantity */}
            <div className="flex items-center gap-4 mb-6">
              <div className="flex items-center border border-brand-200">
                <button
                  onClick={() => setQuantity(q => Math.max(1, q - 1))}
                  className="w-10 h-11 flex items-center justify-center text-brand-700 hover:text-brand-950 transition-colors"
                  aria-label="Decrease quantity"
                >
                  −
                </button>
                <span className="w-10 text-center text-sm font-medium">{quantity}</span>
                <button
                  onClick={() => setQuantity(q => q + 1)}
                  className="w-10 h-11 flex items-center justify-center text-brand-700 hover:text-brand-950 transition-colors"
                  aria-label="Increase quantity"
                >
                  +
                </button>
              </div>
            </div>

            {/* Notification */}
            {notification && (
              <div className="mb-4 py-2 px-4 bg-brand-950 text-white text-sm text-center">
                {notification}
              </div>
            )}

            {/* CTA Buttons */}
            <div className="flex gap-3 mb-6">
              <button
                onClick={handleAddToCart}
                disabled={addingToCart || !inStock}
                className={cn(
                  'flex-1 flex items-center justify-center gap-2 py-4 text-sm font-medium tracking-wide transition-colors',
                  inStock
                    ? 'bg-brand-950 text-white hover:bg-brand-800'
                    : 'bg-brand-100 text-brand-400 cursor-not-allowed',
                )}
                aria-label={inStock ? 'Add to bag' : 'Out of stock'}
              >
                <ShoppingBag className="w-4 h-4" />
                {addingToCart ? 'Adding...' : inStock ? 'Add to bag' : 'Out of stock'}
              </button>
              <button
                onClick={() => setAddedToWishlist(w => !w)}
                className={cn(
                  'w-12 h-12 flex items-center justify-center border transition-colors',
                  addedToWishlist
                    ? 'border-brand-950 bg-brand-950 text-white'
                    : 'border-brand-200 text-brand-700 hover:border-brand-950',
                )}
                aria-label={addedToWishlist ? 'Remove from wishlist' : 'Add to wishlist'}
                aria-pressed={addedToWishlist}
              >
                <Heart className={cn('w-5 h-5', addedToWishlist && 'fill-current')} />
              </button>
            </div>

            {/* Shipping & Returns badges */}
            <div className="flex gap-6 py-4 border-t border-brand-100 mb-4">
              <div className="flex items-center gap-2 text-xs text-brand-500">
                <Truck className="w-4 h-4" />
                Free shipping over $150
              </div>
              <div className="flex items-center gap-2 text-xs text-brand-500">
                <RotateCcw className="w-4 h-4" />
                30-day returns
              </div>
            </div>

            {/* Accordions */}
            <div>
              {product.description && (
                <Accordion title="Description">
                  <p>{product.description}</p>
                </Accordion>
              )}
              {product.material && (
                <Accordion title="Materials">
                  <p>{product.material}</p>
                </Accordion>
              )}
              {product.care_instructions && (
                <Accordion title="Care Instructions">
                  <p>{product.care_instructions}</p>
                </Accordion>
              )}
              <Accordion title="Shipping & Returns">
                <p>
                  Free standard shipping on orders over $150. Express delivery available at checkout.
                  Returns accepted within 30 days of delivery — items must be unworn with tags attached.
                </p>
              </Accordion>
            </div>
          </div>
        </div>
      </div>
    </div>
  )
}
