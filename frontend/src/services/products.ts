/**
 * Product API service.
 * All product-related API calls and TanStack Query hooks live here.
 */

import { useQuery } from '@tanstack/react-query'
import { apiClient } from '@/lib/api-client'
import type {
  Product,
  Category,
  Collection,
  ProductFilters,
  PaginatedData,
} from '@/types'

const API = '/api/v1'

// ===========================
// Query Keys
// ===========================
export const productKeys = {
  all: ['products'] as const,
  lists: () => [...productKeys.all, 'list'] as const,
  list: (filters: ProductFilters) => [...productKeys.lists(), filters] as const,
  detail: (id: string) => [...productKeys.all, 'detail', id] as const,
  slug: (slug: string) => [...productKeys.all, 'slug', slug] as const,
  featured: () => [...productKeys.all, 'featured'] as const,
  newArrivals: () => [...productKeys.all, 'new-arrivals'] as const,
  sale: (page: number) => [...productKeys.all, 'sale', page] as const,
}

export const categoryKeys = {
  all: ['categories'] as const,
  list: () => [...categoryKeys.all, 'list'] as const,
  detail: (id: string) => [...categoryKeys.all, id] as const,
  products: (id: string, page: number) => [...categoryKeys.all, id, 'products', page] as const,
}

export const collectionKeys = {
  all: ['collections'] as const,
  list: () => [...collectionKeys.all, 'list'] as const,
  detail: (slug: string) => [...collectionKeys.all, slug] as const,
  products: (slug: string, page: number) => [...collectionKeys.all, slug, 'products', page] as const,
}

// ===========================
// API Fetchers
// ===========================

async function fetchProducts(filters: ProductFilters = {}) {
  const params = new URLSearchParams()
  Object.entries(filters).forEach(([key, val]) => {
    if (val !== undefined && val !== null && val !== '') {
      if (Array.isArray(val)) {
        val.forEach(v => params.append(key, String(v)))
      } else {
        params.set(key, String(val))
      }
    }
  })
  const { data } = await apiClient.get(`${API}/products?${params}`)
  return data.data as PaginatedData<Product>
}

async function fetchProductBySlug(slug: string) {
  const { data } = await apiClient.get(`${API}/products/slug/${slug}`)
  return data.data as Product
}

async function fetchFeaturedProducts(limit = 8) {
  const { data } = await apiClient.get(`${API}/products/featured?limit=${limit}`)
  return data.data as Product[]
}

async function fetchNewArrivals(limit = 8) {
  const { data } = await apiClient.get(`${API}/products/new-arrivals?limit=${limit}`)
  return data.data as Product[]
}

async function fetchSaleProducts(page = 1, limit = 24) {
  const { data } = await apiClient.get(`${API}/products/sale?page=${page}&limit=${limit}`)
  return data.data as PaginatedData<Product>
}

async function fetchCategories() {
  const { data } = await apiClient.get(`${API}/categories`)
  return data.data as Category[]
}

async function fetchCategoryProducts(categoryId: string, page = 1, sort = 'newest') {
  const { data } = await apiClient.get(
    `${API}/categories/${categoryId}/products?page=${page}&sort=${sort}`
  )
  return data.data as PaginatedData<Product>
}

async function fetchCollections() {
  const { data } = await apiClient.get(`${API}/collections`)
  return data.data as Collection[]
}

async function fetchCollectionBySlug(slug: string) {
  const { data } = await apiClient.get(`${API}/collections/${slug}`)
  return data.data as Collection
}

async function fetchCollectionProducts(slug: string, page = 1, sort = 'newest') {
  const { data } = await apiClient.get(
    `${API}/collections/${slug}/products?page=${page}&sort=${sort}`
  )
  return data.data as PaginatedData<Product>
}

async function searchProducts(filters: ProductFilters) {
  const params = new URLSearchParams()
  Object.entries(filters).forEach(([key, val]) => {
    if (val !== undefined && val !== null && val !== '') {
      if (Array.isArray(val)) {
        val.forEach(v => params.append(key, String(v)))
      } else {
        params.set(key, String(val))
      }
    }
  })
  const { data } = await apiClient.get(`${API}/search?${params}`)
  return data.data as PaginatedData<Product>
}

// ===========================
// Hooks
// ===========================

export function useProducts(filters: ProductFilters = {}) {
  return useQuery({
    queryKey: productKeys.list(filters),
    queryFn: () => fetchProducts(filters),
  })
}

export function useProductBySlug(slug: string) {
  return useQuery({
    queryKey: productKeys.slug(slug),
    queryFn: () => fetchProductBySlug(slug),
    enabled: !!slug,
  })
}

export function useFeaturedProducts(limit = 8) {
  return useQuery({
    queryKey: productKeys.featured(),
    queryFn: () => fetchFeaturedProducts(limit),
    staleTime: 1000 * 60 * 10,
  })
}

export function useNewArrivals(limit = 8) {
  return useQuery({
    queryKey: productKeys.newArrivals(),
    queryFn: () => fetchNewArrivals(limit),
    staleTime: 1000 * 60 * 10,
  })
}

export function useSaleProducts(page = 1) {
  return useQuery({
    queryKey: productKeys.sale(page),
    queryFn: () => fetchSaleProducts(page),
  })
}

export function useCategories() {
  return useQuery({
    queryKey: categoryKeys.list(),
    queryFn: fetchCategories,
    staleTime: 1000 * 60 * 30, // categories are slow-changing
  })
}

export function useCategoryProducts(categoryId: string, page = 1, sort = 'newest') {
  return useQuery({
    queryKey: categoryKeys.products(categoryId, page),
    queryFn: () => fetchCategoryProducts(categoryId, page, sort),
    enabled: !!categoryId,
  })
}

export function useCollections() {
  return useQuery({
    queryKey: collectionKeys.list(),
    queryFn: fetchCollections,
    staleTime: 1000 * 60 * 30,
  })
}

export function useCollectionBySlug(slug: string) {
  return useQuery({
    queryKey: collectionKeys.detail(slug),
    queryFn: () => fetchCollectionBySlug(slug),
    enabled: !!slug,
  })
}

export function useCollectionProducts(slug: string, page = 1, sort = 'newest') {
  return useQuery({
    queryKey: collectionKeys.products(slug, page),
    queryFn: () => fetchCollectionProducts(slug, page, sort),
    enabled: !!slug,
  })
}

export function useSearchProducts(filters: ProductFilters) {
  return useQuery({
    queryKey: ['search', filters],
    queryFn: () => searchProducts(filters),
    enabled: !!filters.q,
  })
}
