import { useState } from 'react'
import { Link } from 'react-router-dom'
import { useForm } from 'react-hook-form'
import { zodResolver } from '@hookform/resolvers/zod'
import { z } from 'zod'
import { Check } from 'lucide-react'
import { supabase } from '@/lib/supabase'
import { cn } from '@/utils'

const schema = z.object({ email: z.string().email('Please enter a valid email') })
type Form = z.infer<typeof schema>

export default function ForgotPasswordPage() {
  const [sent, setSent] = useState(false)
  const { register, handleSubmit, formState: { errors, isSubmitting } } = useForm<Form>({
    resolver: zodResolver(schema),
  })

  const onSubmit = async (data: Form) => {
    await supabase.auth.resetPasswordForEmail(data.email, {
      redirectTo: `${window.location.origin}/reset-password`,
    })
    setSent(true) // Always show success to prevent email enumeration
  }

  if (sent) {
    return (
      <div className="min-h-screen flex items-center justify-center py-16 px-4 bg-brand-50">
        <div className="w-full max-w-md text-center bg-white p-10 shadow-sm">
          <div className="w-14 h-14 bg-green-100 rounded-full flex items-center justify-center mx-auto mb-6">
            <Check className="w-7 h-7 text-green-600" />
          </div>
          <h2 className="font-serif text-2xl font-semibold text-brand-950 mb-3">Check your inbox</h2>
          <p className="text-brand-500 text-sm mb-6">
            If an account exists for that email, we sent a reset link. Check your spam folder too.
          </p>
          <Link to="/login" className="text-sm text-brand-600 underline">Back to login</Link>
        </div>
      </div>
    )
  }

  return (
    <div className="min-h-screen flex items-center justify-center py-16 px-4 bg-brand-50">
      <div className="w-full max-w-md">
        <div className="text-center mb-10">
          <Link to="/" className="font-serif text-3xl font-semibold text-brand-950 tracking-tight">MAISON</Link>
          <p className="mt-3 text-brand-500 text-sm">Reset your password</p>
        </div>
        <div className="bg-white p-8 shadow-sm">
          <p className="text-sm text-brand-500 mb-6">
            Enter your email and we'll send you a link to reset your password.
          </p>
          <form onSubmit={handleSubmit(onSubmit)} noValidate className="space-y-4">
            <div>
              <label htmlFor="email" className="label">Email address</label>
              <input
                id="email"
                type="email"
                autoComplete="email"
                className={cn('input', errors.email && 'border-red-400')}
                {...register('email')}
              />
              {errors.email && <p className="mt-1 text-xs text-red-500">{errors.email.message}</p>}
            </div>
            <button type="submit" disabled={isSubmitting} className="w-full btn-primary py-4">
              {isSubmitting ? 'Sending…' : 'Send reset link'}
            </button>
          </form>
          <p className="mt-6 text-center text-sm text-brand-500">
            <Link to="/login" className="text-brand-950 font-medium hover:underline">Back to login</Link>
          </p>
        </div>
      </div>
    </div>
  )
}
