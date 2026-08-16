import { useForm } from 'react-hook-form'
import { zodResolver } from '@hookform/resolvers/zod'
import { z } from 'zod'
import { useState } from 'react'
import { useAuth } from '@/context/AuthContext'
import { apiClient } from '@/lib/api-client'
import { cn } from '@/utils'

const schema = z.object({
  full_name: z.string().min(2, 'Name must be at least 2 characters').max(255),
  phone: z.string().max(50).optional().or(z.literal('')),
})

type Form = z.infer<typeof schema>

export default function AccountProfile() {
  const { profile, refreshProfile } = useAuth()
  const [saved, setSaved] = useState(false)
  const [serverError, setServerError] = useState<string | null>(null)

  const { register, handleSubmit, formState: { errors, isSubmitting } } = useForm<Form>({
    resolver: zodResolver(schema),
    defaultValues: {
      full_name: profile?.full_name ?? '',
      phone: profile?.phone ?? '',
    },
  })

  const onSubmit = async (data: Form) => {
    setServerError(null)
    try {
      await apiClient.patch('/api/v1/auth/profile', {
        full_name: data.full_name,
        phone: data.phone || null,
      })
      await refreshProfile()
      setSaved(true)
      setTimeout(() => setSaved(false), 3000)
    } catch {
      setServerError('Failed to update profile. Please try again.')
    }
  }

  return (
    <div>
      <h1 className="font-serif text-2xl font-semibold text-brand-950 mb-6">Profile</h1>

      <div className="max-w-md">
        {serverError && (
          <div className="mb-4 px-4 py-3 bg-red-50 border border-red-200 text-sm text-red-600">
            {serverError}
          </div>
        )}
        {saved && (
          <div className="mb-4 px-4 py-3 bg-green-50 border border-green-200 text-sm text-green-700">
            Profile updated successfully
          </div>
        )}

        <form onSubmit={handleSubmit(onSubmit)} className="space-y-4">
          <div>
            <label htmlFor="email" className="label">Email address</label>
            <input
              id="email"
              type="email"
              value={profile?.email ?? ''}
              disabled
              className="input bg-brand-50 text-brand-400 cursor-not-allowed"
            />
            <p className="mt-1 text-xs text-brand-400">
              Email cannot be changed here. Contact support if needed.
            </p>
          </div>

          <div>
            <label htmlFor="full_name" className="label">Full name</label>
            <input
              id="full_name"
              type="text"
              autoComplete="name"
              className={cn('input', errors.full_name && 'border-red-400')}
              {...register('full_name')}
            />
            {errors.full_name && (
              <p className="mt-1 text-xs text-red-500">{errors.full_name.message}</p>
            )}
          </div>

          <div>
            <label htmlFor="phone" className="label">Phone number <span className="text-brand-400 font-normal">(optional)</span></label>
            <input
              id="phone"
              type="tel"
              autoComplete="tel"
              className="input"
              placeholder="+1 (555) 000-0000"
              {...register('phone')}
            />
          </div>

          <button
            type="submit"
            disabled={isSubmitting}
            className="btn-primary w-full py-3"
          >
            {isSubmitting ? 'Saving…' : 'Save changes'}
          </button>
        </form>
      </div>
    </div>
  )
}
