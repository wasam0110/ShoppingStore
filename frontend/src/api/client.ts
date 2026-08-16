/**
 * Centralized Axios API client.
 * All API calls go through this client — never raw fetch in components.
 */

import axios, { type AxiosError, type AxiosInstance, type AxiosRequestConfig } from 'axios'
import type { ApiErrorResponse, ApiSuccessResponse } from '@/types'

const BASE_URL = import.meta.env.VITE_API_URL ?? ''

export class ApiError extends Error {
  readonly code: string
  readonly status: number
  readonly details: unknown

  constructor(code: string, message: string, status: number, details?: unknown) {
    super(message)
    this.name = 'ApiError'
    this.code = code
    this.status = status
    this.details = details
  }
}

function createApiClient(): AxiosInstance {
  const client = axios.create({
    baseURL: BASE_URL,
    headers: { 'Content-Type': 'application/json' },
    timeout: 30_000,
  })

  // Attach auth token to every request
  client.interceptors.request.use(async (config) => {
    try {
      const { supabase } = await import('@/lib/supabase')
      const { data } = await supabase.auth.getSession()
      const token = data.session?.access_token
      if (token) config.headers.Authorization = `Bearer ${token}`
    } catch {
      // No session — continue without token
    }
    return config
  })

  // Translate server errors into ApiError
  client.interceptors.response.use(
    (response) => response,
    async (error: AxiosError<ApiErrorResponse>) => {
      const status = error.response?.status ?? 0
      const serverError = error.response?.data

      if (status === 401) {
        try {
          const { supabase } = await import('@/lib/supabase')
          await supabase.auth.signOut()
        } catch { /* ignore */ }
      }

      if (serverError && !serverError.success) {
        throw new ApiError(
          serverError.error.code,
          serverError.error.message,
          status,
          serverError.error.details,
        )
      }

      throw new ApiError(
        'NETWORK_ERROR',
        error.message || 'Network error. Please check your connection.',
        status,
      )
    },
  )

  return client
}

export const apiClient = createApiClient()

export async function apiGet<T>(url: string, config?: AxiosRequestConfig): Promise<ApiSuccessResponse<T>> {
  const res = await apiClient.get<ApiSuccessResponse<T>>(url, config)
  return res.data
}

export async function apiPost<T>(url: string, data?: unknown, config?: AxiosRequestConfig): Promise<ApiSuccessResponse<T>> {
  const res = await apiClient.post<ApiSuccessResponse<T>>(url, data, config)
  return res.data
}

export async function apiPatch<T>(url: string, data?: unknown, config?: AxiosRequestConfig): Promise<ApiSuccessResponse<T>> {
  const res = await apiClient.patch<ApiSuccessResponse<T>>(url, data, config)
  return res.data
}

export async function apiDelete<T = void>(url: string, config?: AxiosRequestConfig): Promise<ApiSuccessResponse<T>> {
  const res = await apiClient.delete<ApiSuccessResponse<T>>(url, config)
  return res.data
}
