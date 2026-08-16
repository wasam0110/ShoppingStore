import {
  createContext,
  useContext,
  useEffect,
  useState,
  useCallback,
  type ReactNode,
} from 'react'
import { apiClient } from '@/lib/api-client'
import type { Cart, CartItem } from '@/types'
import { useAuth } from './AuthContext'

// ===========================
// Context Types
// ===========================

interface CartContextValue {
  cart: Cart | null
  isLoading: boolean
  itemCount: number
  subtotal: number
  addItem: (productId: string, variantId: string, quantity: number) => Promise<void>
  removeItem: (itemId: string) => Promise<void>
  updateQuantity: (itemId: string, quantity: number) => Promise<void>
  clearCart: () => Promise<void>
  saveForLater: (itemId: string) => Promise<void>
  refreshCart: () => Promise<void>
}

// ===========================
// Context
// ===========================

const CartContext = createContext<CartContextValue | undefined>(undefined)

// ===========================
// Provider
// ===========================

export function CartProvider({ children }: { children: ReactNode }) {
  const { isAuthenticated } = useAuth()
  const [cart, setCart] = useState<Cart | null>(null)
  const [isLoading, setIsLoading] = useState(false)

  const refreshCart = useCallback(async () => {
    if (!isAuthenticated) return
    setIsLoading(true)
    try {
      const response = await apiClient.get<{ success: boolean; data: Cart }>('/cart')
      setCart(response.data.data)
    } catch (error) {
      console.error('Failed to load cart:', error)
    } finally {
      setIsLoading(false)
    }
  }, [isAuthenticated])

  useEffect(() => {
    if (isAuthenticated) {
      refreshCart()
    } else {
      setCart(null)
    }
  }, [isAuthenticated, refreshCart])

  const addItem = async (productId: string, variantId: string, quantity: number) => {
    const response = await apiClient.post<{ success: boolean; data: Cart }>(
      '/cart/items',
      { product_id: productId, variant_id: variantId, quantity }
    )
    setCart(response.data.data)
  }

  const removeItem = async (itemId: string) => {
    const response = await apiClient.delete<{ success: boolean; data: Cart }>(
      `/cart/items/${itemId}`
    )
    setCart(response.data.data)
  }

  const updateQuantity = async (itemId: string, quantity: number) => {
    const response = await apiClient.patch<{ success: boolean; data: Cart }>(
      `/cart/items/${itemId}`,
      { quantity }
    )
    setCart(response.data.data)
  }

  const clearCart = async () => {
    await apiClient.delete('/cart')
    setCart((prev) => (prev ? { ...prev, items: [], item_count: 0, subtotal: 0 } : null))
  }

  const saveForLater = async (itemId: string) => {
    await apiClient.patch(`/cart/items/${itemId}/save-for-later`)
    await refreshCart()
  }

  const itemCount = cart?.item_count ?? 0
  const subtotal = cart?.subtotal ?? 0

  return (
    <CartContext.Provider
      value={{
        cart,
        isLoading,
        itemCount,
        subtotal,
        addItem,
        removeItem,
        updateQuantity,
        clearCart,
        saveForLater,
        refreshCart,
      }}
    >
      {children}
    </CartContext.Provider>
  )
}

// ===========================
// Hook
// ===========================

export function useCart(): CartContextValue {
  const context = useContext(CartContext)
  if (!context) {
    throw new Error('useCart must be used within a CartProvider')
  }
  return context
}

// ===========================
// Cart item helper
// ===========================

export function isInCart(cart: Cart | null, variantId: string): CartItem | undefined {
  return cart?.items.find((item) => item.variant_id === variantId)
}
