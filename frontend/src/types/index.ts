// ===========================
// API Response Types
// ===========================

export interface ApiSuccessResponse<T = unknown> {
  success: true
  data: T
  message: string
}

export interface ApiErrorResponse {
  success: false
  error: {
    code: string
    message: string
    details?: ValidationErrorDetail[] | Record<string, unknown>
  }
}

export interface ValidationErrorDetail {
  field: string
  message: string
  type: string
}

export type ApiResponse<T = unknown> = ApiSuccessResponse<T> | ApiErrorResponse

export interface PaginationMeta {
  page: number
  limit: number
  total: number
  total_pages: number
}

export interface PaginatedData<T> {
  items: T[]
  pagination: PaginationMeta
}

// ===========================
// User / Auth Types
// ===========================

export type UserRole = 'customer' | 'admin' | 'super_admin'

export interface UserProfile {
  id: string
  email: string
  full_name: string | null
  avatar_url: string | null
  phone: string | null
  role: UserRole
  is_active: boolean
  email_verified: boolean
  created_at: string
  updated_at: string
}

export interface AuthUser {
  id: string
  email: string
  profile: UserProfile | null
}

// ===========================
// Product Types
// ===========================

export type ProductStatus = 'draft' | 'published' | 'archived'
export type ProductGender = 'men' | 'women' | 'unisex' | 'kids'

export interface ProductImage {
  id: string
  url: string
  alt_text: string | null
  position: number
  is_primary: boolean
}

export interface ProductVariant {
  id: string
  product_id: string
  sku: string
  size: string
  color: string
  color_hex: string | null
  price: number
  compare_at_price: number | null
  stock_quantity: number
  reserved_quantity: number
  available_quantity: number
  low_stock_threshold: number
  weight: number | null
  is_active: boolean
}

export interface Category {
  id: string
  name: string
  slug: string
  description: string | null
  image_url: string | null
  parent_id: string | null
  position: number
  is_active: boolean
  product_count?: number
}

export interface Collection {
  id: string
  name: string
  slug: string
  description: string | null
  image_url: string | null
  is_active: boolean
  position: number
  product_count?: number
}

export interface Product {
  id: string
  name: string
  slug: string
  description: string | null
  short_description: string | null
  category_id: string | null
  category: Category | null
  collections: Collection[]
  price: number
  compare_at_price: number | null
  sku: string
  material: string | null
  care_instructions: string | null
  gender: ProductGender | null
  status: ProductStatus
  is_featured: boolean
  images: ProductImage[]
  variants: ProductVariant[]
  average_rating: number | null
  review_count: number
  seo_title: string | null
  seo_description: string | null
  created_at: string
  updated_at: string
}

// ===========================
// Cart Types
// ===========================

export interface CartItem {
  id: string
  product_id: string
  variant_id: string
  product: Pick<Product, 'id' | 'name' | 'slug' | 'images'>
  variant: ProductVariant
  quantity: number
  unit_price: number
  total_price: number
}

export interface Cart {
  id: string
  items: CartItem[]
  subtotal: number
  item_count: number
}

// ===========================
// Order Types
// ===========================

export type OrderStatus =
  | 'pending'
  | 'confirmed'
  | 'processing'
  | 'shipped'
  | 'delivered'
  | 'cancelled'
  | 'returned'
  | 'refunded'

export type PaymentStatus =
  | 'pending'
  | 'processing'
  | 'succeeded'
  | 'failed'
  | 'refunded'
  | 'partially_refunded'

export interface OrderItem {
  id: string
  product_name: string
  product_sku: string
  size: string
  color: string
  quantity: number
  unit_price: number
  total_price: number
  image_url: string | null
}

export interface Address {
  id: string
  full_name: string
  address_line_1: string
  address_line_2: string | null
  city: string
  state: string | null
  postal_code: string
  country: string
  phone: string | null
  is_default: boolean
}

export interface Order {
  id: string
  order_number: string
  status: OrderStatus
  payment_status: PaymentStatus
  items: OrderItem[]
  subtotal: number
  shipping_amount: number
  tax_amount: number
  discount_amount: number
  total_amount: number
  shipping_address: Omit<Address, 'id' | 'is_default'>
  billing_address: Omit<Address, 'id' | 'is_default'>
  tracking_number: string | null
  tracking_url: string | null
  notes: string | null
  created_at: string
  updated_at: string
}

// ===========================
// Review Types
// ===========================

export interface Review {
  id: string
  product_id: string
  user_id: string
  reviewer_name: string
  rating: number
  title: string | null
  body: string | null
  is_verified_purchase: boolean
  is_approved: boolean
  created_at: string
}

// ===========================
// Search / Filter Types
// ===========================

export interface ProductFilters {
  q?: string
  category?: string
  collection?: string
  min_price?: number
  max_price?: number
  size?: string[]
  color?: string[]
  gender?: ProductGender
  availability?: 'in_stock' | 'all'
  sort?: 'newest' | 'price_asc' | 'price_desc' | 'popular' | 'rating'
  page?: number
  limit?: number
}

// ===========================
// Notification Types
// ===========================

export type NotificationType =
  | 'order_confirmed'
  | 'payment_success'
  | 'order_shipped'
  | 'order_delivered'
  | 'refund'
  | 'return_update'
  | 'security_alert'
  | 'promotion'

export interface Notification {
  id: string
  type: NotificationType
  title: string
  message: string
  is_read: boolean
  data: Record<string, unknown> | null
  created_at: string
}

// ===========================
// CMS / Content Types
// ===========================

export interface HomepageSection {
  id: string
  type: 'hero' | 'featured_collection' | 'new_arrivals' | 'editorial' | 'banner'
  title: string | null
  subtitle: string | null
  image_url: string | null
  link_url: string | null
  link_text: string | null
  position: number
  is_active: boolean
  data: Record<string, unknown>
}

export interface Page {
  id: string
  title: string
  slug: string
  content: string
  seo_title: string | null
  seo_description: string | null
  is_published: boolean
  updated_at: string
}

export interface FAQ {
  id: string
  question: string
  answer: string
  category: string | null
  position: number
}

// ===========================
// Coupon Types
// ===========================

export type CouponType = 'percentage' | 'fixed' | 'free_shipping'

export interface CouponValidation {
  is_valid: boolean
  coupon_code: string
  discount_type: CouponType
  discount_value: number
  discount_amount: number
  message: string
}

// ===========================
// Utility Types
// ===========================

export type SortDirection = 'asc' | 'desc'

export interface SelectOption {
  value: string
  label: string
}

// ===========================
// Type Aliases (backwards compatibility)
// ===========================

/** @deprecated Use UserProfile instead */
export type Profile = UserProfile
