import { useState } from 'react'
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query'
import { Plus, Trash2, Star } from 'lucide-react'
import { apiClient } from '@/lib/api-client'
import { cn } from '@/utils'

interface Address {
  id: string; full_name: string; address_line_1: string; address_line_2: string | null
  city: string; state: string | null; postal_code: string; country: string
  phone: string | null; is_default: boolean
}

export default function AccountAddresses() {
  const qc = useQueryClient()
  const [adding, setAdding] = useState(false)

  const { data: addresses = [], isLoading } = useQuery<Address[]>({
    queryKey: ['addresses'],
    queryFn: async () => { const { data } = await apiClient.get('/api/v1/addresses'); return data.data ?? [] },
  })

  const deleteMutation = useMutation({
    mutationFn: (id: string) => apiClient.delete(`/api/v1/addresses/${id}`),
    onSuccess: () => qc.invalidateQueries({ queryKey: ['addresses'] }),
  })

  const defaultMutation = useMutation({
    mutationFn: (id: string) => apiClient.post(`/api/v1/addresses/${id}/default`),
    onSuccess: () => qc.invalidateQueries({ queryKey: ['addresses'] }),
  })

  return (
    <div>
      <div className="flex items-center justify-between mb-6">
        <h1 className="font-serif text-2xl font-semibold text-brand-950">Addresses</h1>
        <button onClick={() => setAdding(a => !a)} className="btn-secondary px-4 py-2 text-sm flex items-center gap-2">
          <Plus className="w-4 h-4" /> Add address
        </button>
      </div>

      {adding && (
        <AddAddressForm
          onSuccess={() => { setAdding(false); qc.invalidateQueries({ queryKey: ['addresses'] }) }}
          onCancel={() => setAdding(false)}
        />
      )}

      {isLoading ? (
        <div className="space-y-3">{[1,2].map(i => <div key={i} className="h-28 bg-brand-50 animate-pulse" />)}</div>
      ) : addresses.length === 0 && !adding ? (
        <div className="border border-brand-100 p-10 text-center">
          <p className="text-brand-400 text-sm">No saved addresses</p>
        </div>
      ) : (
        <div className="space-y-3">
          {addresses.map(addr => (
            <div key={addr.id} className={cn('border p-5', addr.is_default ? 'border-brand-950' : 'border-brand-100')}>
              <div className="flex items-start justify-between">
                <div>
                  <div className="flex items-center gap-2 mb-1">
                    <p className="text-sm font-medium text-brand-950">{addr.full_name}</p>
                    {addr.is_default && (
                      <span className="text-xs bg-brand-950 text-white px-2 py-0.5 flex items-center gap-1">
                        <Star className="w-3 h-3 fill-current" /> Default
                      </span>
                    )}
                  </div>
                  <address className="text-sm text-brand-500 not-italic">
                    {addr.address_line_1}{addr.address_line_2 && `, ${addr.address_line_2}`}<br />
                    {addr.city}{addr.state && `, ${addr.state}`} {addr.postal_code}<br />
                    {addr.country}
                  </address>
                </div>
                <div className="flex items-center gap-2">
                  {!addr.is_default && (
                    <button onClick={() => defaultMutation.mutate(addr.id)} className="text-xs text-brand-500 hover:text-brand-950 underline">
                      Set default
                    </button>
                  )}
                  <button onClick={() => deleteMutation.mutate(addr.id)} className="text-brand-300 hover:text-red-500" aria-label="Delete address">
                    <Trash2 className="w-4 h-4" />
                  </button>
                </div>
              </div>
            </div>
          ))}
        </div>
      )}
    </div>
  )
}

function AddAddressForm({ onSuccess, onCancel }: { onSuccess: () => void; onCancel: () => void }) {
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState<string | null>(null)

  const handleSubmit = async (e: React.FormEvent<HTMLFormElement>) => {
    e.preventDefault()
    setLoading(true)
    setError(null)
    try {
      const form = new FormData(e.currentTarget)
      await apiClient.post('/api/v1/addresses', {
        full_name: form.get('full_name'),
        address_line_1: form.get('address_line_1'),
        address_line_2: form.get('address_line_2') || null,
        city: form.get('city'),
        state: form.get('state') || null,
        postal_code: form.get('postal_code'),
        country: (form.get('country') as string)?.toUpperCase(),
        phone: form.get('phone') || null,
        is_default: form.get('is_default') === 'on',
      })
      onSuccess()
    } catch { setError('Failed to save address') } finally { setLoading(false) }
  }

  return (
    <div className="border border-brand-200 p-5 mb-4">
      <h2 className="font-medium text-brand-950 mb-4 text-sm">New address</h2>
      {error && <div className="mb-3 text-sm text-red-600 bg-red-50 px-3 py-2">{error}</div>}
      <form onSubmit={handleSubmit} className="space-y-3">
        <div><label className="label text-xs">Full name</label><input name="full_name" required className="input py-2 text-sm" /></div>
        <div><label className="label text-xs">Address</label><input name="address_line_1" required className="input py-2 text-sm" /></div>
        <div><label className="label text-xs">Apt / Suite</label><input name="address_line_2" className="input py-2 text-sm" /></div>
        <div className="grid grid-cols-2 gap-3">
          <div><label className="label text-xs">City</label><input name="city" required className="input py-2 text-sm" /></div>
          <div><label className="label text-xs">State</label><input name="state" className="input py-2 text-sm" /></div>
        </div>
        <div className="grid grid-cols-2 gap-3">
          <div><label className="label text-xs">Postal code</label><input name="postal_code" required className="input py-2 text-sm" /></div>
          <div><label className="label text-xs">Country (2-letter)</label><input name="country" required maxLength={2} placeholder="US" className="input py-2 text-sm uppercase" /></div>
        </div>
        <div><label className="label text-xs">Phone</label><input name="phone" type="tel" className="input py-2 text-sm" /></div>
        <label className="flex items-center gap-2 text-sm text-brand-600">
          <input type="checkbox" name="is_default" className="rounded" /> Set as default address
        </label>
        <div className="flex gap-3 pt-1">
          <button type="submit" disabled={loading} className="btn-primary px-5 py-2 text-sm">
            {loading ? 'Saving…' : 'Save address'}
          </button>
          <button type="button" onClick={onCancel} className="btn-ghost px-5 py-2 text-sm">Cancel</button>
        </div>
      </form>
    </div>
  )
}
