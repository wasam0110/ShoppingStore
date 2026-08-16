import { useParams, useNavigate, Link } from 'react-router-dom'
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query'
import { useForm } from 'react-hook-form'
import { ArrowLeft, Save, Eye, Archive } from 'lucide-react'
import { apiClient } from '@/lib/api-client'
import { cn } from '@/utils'

interface ProductFormData {
  name: string
  slug: string
  sku: string
  price: string
  compare_at_price: string
  short_description: string
  description: string
  material: string
  care_instructions: string
  gender: string
  is_featured: boolean
  seo_title: string
  seo_description: string
}

interface AdminVariant {
  id: string
  size: string
  color: string
  available_quantity: number
}

interface AdminProduct {
  id: string
  name: string
  slug: string
  sku: string
  price: number
  compare_at_price: number | null
  short_description: string | null
  description: string | null
  material: string | null
  care_instructions: string | null
  gender: string | null
  is_featured: boolean
  status: string
  seo_title: string | null
  seo_description: string | null
  variants: AdminVariant[]
}

const FIELD_LABELS: Record<keyof ProductFormData, string> = {
  name: 'Product name',
  slug: 'Slug',
  sku: 'SKU',
  price: 'Price ($)',
  compare_at_price: 'Compare-at price ($)',
  short_description: 'Short description',
  description: 'Description',
  material: 'Material',
  care_instructions: 'Care instructions',
  gender: 'Gender',
  is_featured: 'Featured',
  seo_title: 'SEO title',
  seo_description: 'SEO description',
}

export default function AdminProductForm() {
  const { id } = useParams<{ id?: string }>()
  const navigate = useNavigate()
  const qc = useQueryClient()
  const isNew = !id || id === 'new'

  const { data: product } = useQuery<AdminProduct>({
    queryKey: ['admin', 'products', id],
    queryFn: async () => {
      const { data } = await apiClient.get(`/api/v1/admin/products/${id}`)
      return data.data as AdminProduct
    },
    enabled: !isNew,
  })

  const defaultValues: ProductFormData = {
    name: product?.name ?? '',
    slug: product?.slug ?? '',
    sku: product?.sku ?? '',
    price: product?.price != null ? String(product.price) : '',
    compare_at_price: product?.compare_at_price != null ? String(product.compare_at_price) : '',
    short_description: product?.short_description ?? '',
    description: product?.description ?? '',
    material: product?.material ?? '',
    care_instructions: product?.care_instructions ?? '',
    gender: product?.gender ?? '',
    is_featured: product?.is_featured ?? false,
    seo_title: product?.seo_title ?? '',
    seo_description: product?.seo_description ?? '',
  }

  const { register, handleSubmit, formState: { errors: _errors, isSubmitting } } = useForm<ProductFormData>({
    values: defaultValues,
  })

  const saveMutation = useMutation({
    mutationFn: async (data: ProductFormData) => {
      const payload = {
        name: data.name,
        slug: data.slug,
        sku: data.sku,
        price: data.price,
        compare_at_price: data.compare_at_price || null,
        short_description: data.short_description || null,
        description: data.description || null,
        material: data.material || null,
        care_instructions: data.care_instructions || null,
        gender: data.gender || null,
        is_featured: data.is_featured,
        seo_title: data.seo_title || null,
        seo_description: data.seo_description || null,
      }
      if (isNew) {
        return apiClient.post('/api/v1/admin/products', { ...payload, variants: [] })
      }
      return apiClient.patch(`/api/v1/admin/products/${id}`, payload)
    },
    onSuccess: (response) => {
      qc.invalidateQueries({ queryKey: ['admin', 'products'] })
      if (isNew && response.data?.data?.id) {
        navigate(`/admin/products/${response.data.data.id}`)
      }
    },
  })

  const publishMutation = useMutation({
    mutationFn: () => apiClient.post(`/api/v1/admin/products/${id}/publish`),
    onSuccess: () => qc.invalidateQueries({ queryKey: ['admin', 'products', id] }),
  })

  const archiveMutation = useMutation({
    mutationFn: () => apiClient.post(`/api/v1/admin/products/${id}/archive`),
    onSuccess: () => qc.invalidateQueries({ queryKey: ['admin', 'products', id] }),
  })

  return (
    <div>
      <div className="flex items-center justify-between mb-6">
        <div className="flex items-center gap-3">
          <Link to="/admin/products" className="text-brand-400 hover:text-brand-950">
            <ArrowLeft className="w-5 h-5" />
          </Link>
          <h1 className="font-serif text-2xl font-semibold text-brand-950">
            {isNew ? 'New product' : 'Edit product'}
          </h1>
          {product?.status && (
            <span className={cn('text-xs px-2 py-0.5',
              product.status === 'published' ? 'bg-green-50 text-green-700' : 'bg-brand-50 text-brand-500'
            )}>
              {product.status}
            </span>
          )}
        </div>

        <div className="flex items-center gap-2">
          {!isNew && product?.status === 'draft' && (
            <button
              type="button"
              onClick={() => publishMutation.mutate()}
              disabled={publishMutation.isPending}
              className="btn-secondary px-4 py-2 text-sm flex items-center gap-1.5"
            >
              <Eye className="w-3.5 h-3.5" /> Publish
            </button>
          )}
          {!isNew && product?.status === 'published' && (
            <button
              type="button"
              onClick={() => archiveMutation.mutate()}
              disabled={archiveMutation.isPending}
              className="btn-secondary px-4 py-2 text-sm flex items-center gap-1.5"
            >
              <Archive className="w-3.5 h-3.5" /> Archive
            </button>
          )}
          <button
            type="button"
            onClick={() => handleSubmit(d => saveMutation.mutate(d))()}
            disabled={isSubmitting || saveMutation.isPending}
            className="btn-primary px-4 py-2 text-sm flex items-center gap-1.5"
          >
            <Save className="w-3.5 h-3.5" />
            {saveMutation.isPending ? 'Saving…' : 'Save'}
          </button>
        </div>
      </div>

      <div className="grid md:grid-cols-3 gap-6">
        {/* Main */}
        <div className="md:col-span-2 space-y-4">
          <div className="bg-white border border-brand-100 p-5 space-y-4">
            <div>
              <label className="label">{FIELD_LABELS.name} *</label>
              <input className="input" {...register('name')} />
            </div>
            <div className="grid grid-cols-2 gap-4">
              <div>
                <label className="label">{FIELD_LABELS.slug} *</label>
                <input className="input" placeholder="e.g. classic-white-tee" {...register('slug')} />
              </div>
              <div>
                <label className="label">{FIELD_LABELS.sku} *</label>
                <input className="input" placeholder="e.g. WHITE-TEE-001" {...register('sku')} />
              </div>
            </div>
            <div>
              <label className="label">{FIELD_LABELS.short_description}</label>
              <textarea rows={2} className="input resize-none" {...register('short_description')} />
            </div>
            <div>
              <label className="label">{FIELD_LABELS.description}</label>
              <textarea rows={5} className="input resize-none" {...register('description')} />
            </div>
          </div>

          <div className="bg-white border border-brand-100 p-5 space-y-4">
            <h2 className="font-medium text-brand-950 text-sm">Pricing</h2>
            <div className="grid grid-cols-2 gap-4">
              <div>
                <label className="label">{FIELD_LABELS.price}</label>
                <input className="input" placeholder="49.99" {...register('price')} />
              </div>
              <div>
                <label className="label">{FIELD_LABELS.compare_at_price}</label>
                <input className="input" placeholder="79.99" {...register('compare_at_price')} />
              </div>
            </div>
          </div>

          <div className="bg-white border border-brand-100 p-5 space-y-4">
            <h2 className="font-medium text-brand-950 text-sm">Details</h2>
            <div>
              <label className="label">{FIELD_LABELS.material}</label>
              <input className="input" placeholder="100% organic cotton" {...register('material')} />
            </div>
            <div>
              <label className="label">{FIELD_LABELS.care_instructions}</label>
              <textarea rows={2} className="input resize-none" {...register('care_instructions')} />
            </div>
          </div>

          <div className="bg-white border border-brand-100 p-5 space-y-4">
            <h2 className="font-medium text-brand-950 text-sm">SEO</h2>
            <div>
              <label className="label">{FIELD_LABELS.seo_title}</label>
              <input className="input" {...register('seo_title')} />
            </div>
            <div>
              <label className="label">{FIELD_LABELS.seo_description}</label>
              <textarea rows={2} className="input resize-none" {...register('seo_description')} />
            </div>
          </div>
        </div>

        {/* Sidebar */}
        <div className="space-y-4">
          <div className="bg-white border border-brand-100 p-5 space-y-4">
            <h2 className="font-medium text-brand-950 text-sm">Organization</h2>
            <div>
              <label className="label">{FIELD_LABELS.gender}</label>
              <select className="input text-sm" {...register('gender')}>
                <option value="">Not specified</option>
                <option value="men">Men</option>
                <option value="women">Women</option>
                <option value="unisex">Unisex</option>
                <option value="kids">Kids</option>
              </select>
            </div>
            <label className="flex items-center gap-2 cursor-pointer">
              <input type="checkbox" className="rounded" {...register('is_featured')} />
              <span className="text-sm text-brand-700">Featured product</span>
            </label>
          </div>

          {!isNew && product?.variants && (
            <div className="bg-white border border-brand-100 p-5">
              <h2 className="font-medium text-brand-950 text-sm mb-3">
                Variants ({product.variants.length})
              </h2>
              {product.variants.length > 0 ? (
                <div className="space-y-2">
                  {product.variants.map(v => (
                    <div key={v.id} className="flex justify-between text-xs text-brand-600 py-1 border-b border-brand-100 last:border-0">
                      <span>{v.size} / {v.color}</span>
                      <span className={v.available_quantity === 0 ? 'text-red-500' : 'text-green-600'}>
                        {v.available_quantity} in stock
                      </span>
                    </div>
                  ))}
                </div>
              ) : (
                <p className="text-xs text-brand-400">No variants. Add via API.</p>
              )}
            </div>
          )}
        </div>
      </div>
    </div>
  )
}
