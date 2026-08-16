/**
 * Registration page — creates a new Supabase Auth account.
 * Password strength validated client-side + server-side.
 */

import { useState } from 'react'
import { Link } from 'react-router-dom'
import { useForm } from 'react-hook-form'
import { zodResolver } from '@hookform/resolvers/zod'
import { z } from 'zod'
import { Eye, EyeOff, Check } from 'lucide-react'
import { useAuth } from '@/context/AuthContext'
import { cn } from '@/utils'

const registerSchema = z
  .object({
    full_name: z.string().min(2, 'Name must be at least 2 characters'),
    email: z.string().email('Please enter a valid email'),
    password: z
      .string()
      .min(8, 'Password must be at least 8 characters')
      .regex(/[A-Z]/, 'Must contain an uppercase letter')
      .regex(/[0-9]/, 'Must contain a number'),
    confirm_password: z.string(),
  })
  .refine(d => d.password === d.confirm_password, {
    message: 'Passwords do not match',
    path: ['confirm_password'],
  })

type RegisterForm = z.infer<typeof registerSchema>

const passwordRules = [
  { label: 'At least 8 characters', test: (p: string) => p.length >= 8 },
  { label: 'One uppercase letter', test: (p: string) => /[A-Z]/.test(p) },
  { label: 'One number', test: (p: string) => /[0-9]/.test(p) },
]

export default function RegisterPage() {
  const { signUp, signInWithGoogle } = useAuth()
  const [showPassword, setShowPassword] = useState(false)
  const [serverError, setServerError] = useState<string | null>(null)
  const [registered, setRegistered] = useState(false)

  const {
    register,
    handleSubmit,
    watch,
    formState: { errors, isSubmitting },
  } = useForm<RegisterForm>({ resolver: zodResolver(registerSchema) })

  const password = watch('password', '')

  const onSubmit = async (data: RegisterForm) => {
    setServerError(null)
    try {
      await signUp(data.email, data.password)
      setRegistered(true)
    } catch (err: unknown) {
      const msg = err instanceof Error ? err.message : 'Registration failed'
      setServerError(
        msg.includes('already registered') ? 'An account with this email already exists.' : msg,
      )
    }
  }

  if (registered) {
    return (
      <div className="min-h-screen flex items-center justify-center py-16 px-4 bg-brand-50">
        <div className="w-full max-w-md text-center bg-white p-10 shadow-sm">
          <div className="w-14 h-14 bg-green-100 rounded-full flex items-center justify-center mx-auto mb-6">
            <Check className="w-7 h-7 text-green-600" />
          </div>
          <h2 className="font-serif text-2xl font-semibold text-brand-950 mb-3">
            Check your email
          </h2>
          <p className="text-brand-500 text-sm mb-6">
            We sent a verification link to your inbox. Click it to activate your account.
          </p>
          <Link to="/login" className="btn-primary w-full block py-4 text-center text-sm">
            Back to login
          </Link>
        </div>
      </div>
    )
  }

  return (
    <div className="min-h-screen flex items-center justify-center py-16 px-4 bg-brand-50">
      <div className="w-full max-w-md">
        <div className="text-center mb-10">
          <Link to="/" className="font-serif text-3xl font-semibold text-brand-950 tracking-tight">
            MAISON
          </Link>
          <p className="mt-3 text-brand-500 text-sm">Create your account</p>
        </div>

        <div className="bg-white p-8 shadow-sm">
          {/* Google OAuth */}
          <button
            type="button"
            onClick={() => signInWithGoogle()}
            className="w-full flex items-center justify-center gap-3 border border-brand-200 py-3 text-sm font-medium text-brand-700 hover:bg-brand-50 transition-colors mb-6"
          >
            <svg className="w-5 h-5" viewBox="0 0 24 24" aria-hidden="true">
              <path fill="#4285F4" d="M22.56 12.25c0-.78-.07-1.53-.2-2.25H12v4.26h5.92c-.26 1.37-1.04 2.53-2.21 3.31v2.77h3.57c2.08-1.92 3.28-4.74 3.28-8.09z" />
              <path fill="#34A853" d="M12 23c2.97 0 5.46-.98 7.28-2.66l-3.57-2.77c-.98.66-2.23 1.06-3.71 1.06-2.86 0-5.29-1.93-6.16-4.53H2.18v2.84C3.99 20.53 7.7 23 12 23z" />
              <path fill="#FBBC05" d="M5.84 14.09c-.22-.66-.35-1.36-.35-2.09s.13-1.43.35-2.09V7.07H2.18C1.43 8.55 1 10.22 1 12s.43 3.45 1.18 4.93l2.85-2.22.81-.62z" />
              <path fill="#EA4335" d="M12 5.38c1.62 0 3.06.56 4.21 1.64l3.15-3.15C17.45 2.09 14.97 1 12 1 7.7 1 3.99 3.47 2.18 7.07l3.66 2.84c.87-2.6 3.3-4.53 6.16-4.53z" />
            </svg>
            Continue with Google
          </button>

          <div className="relative mb-6">
            <div className="absolute inset-0 flex items-center">
              <div className="w-full border-t border-brand-100" />
            </div>
            <div className="relative flex justify-center text-xs">
              <span className="px-3 bg-white text-brand-400">or create with email</span>
            </div>
          </div>

          {serverError && (
            <div className="mb-4 px-4 py-3 bg-red-50 border border-red-200 text-sm text-red-600">
              {serverError}
            </div>
          )}

          <form onSubmit={handleSubmit(onSubmit)} noValidate className="space-y-4">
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
                <p className="mt-1 text-xs text-red-500" role="alert">{errors.full_name.message}</p>
              )}
            </div>

            <div>
              <label htmlFor="email" className="label">Email address</label>
              <input
                id="email"
                type="email"
                autoComplete="email"
                className={cn('input', errors.email && 'border-red-400')}
                {...register('email')}
              />
              {errors.email && (
                <p className="mt-1 text-xs text-red-500" role="alert">{errors.email.message}</p>
              )}
            </div>

            <div>
              <label htmlFor="password" className="label">Password</label>
              <div className="relative">
                <input
                  id="password"
                  type={showPassword ? 'text' : 'password'}
                  autoComplete="new-password"
                  className={cn('input pr-10', errors.password && 'border-red-400')}
                  {...register('password')}
                />
                <button
                  type="button"
                  onClick={() => setShowPassword(s => !s)}
                  className="absolute right-3 top-1/2 -translate-y-1/2 text-brand-400"
                  aria-label={showPassword ? 'Hide password' : 'Show password'}
                >
                  {showPassword ? <EyeOff className="w-4 h-4" /> : <Eye className="w-4 h-4" />}
                </button>
              </div>
              {/* Password strength indicators */}
              {password && (
                <div className="mt-2 space-y-1">
                  {passwordRules.map(rule => (
                    <div key={rule.label} className="flex items-center gap-2">
                      <div className={cn(
                        'w-3.5 h-3.5 rounded-full flex items-center justify-center',
                        rule.test(password) ? 'bg-green-500' : 'bg-brand-200',
                      )}>
                        {rule.test(password) && <Check className="w-2 h-2 text-white" />}
                      </div>
                      <span className={cn(
                        'text-xs',
                        rule.test(password) ? 'text-green-600' : 'text-brand-400',
                      )}>
                        {rule.label}
                      </span>
                    </div>
                  ))}
                </div>
              )}
            </div>

            <div>
              <label htmlFor="confirm_password" className="label">Confirm password</label>
              <input
                id="confirm_password"
                type={showPassword ? 'text' : 'password'}
                autoComplete="new-password"
                className={cn('input', errors.confirm_password && 'border-red-400')}
                {...register('confirm_password')}
              />
              {errors.confirm_password && (
                <p className="mt-1 text-xs text-red-500" role="alert">
                  {errors.confirm_password.message}
                </p>
              )}
            </div>

            <button
              type="submit"
              disabled={isSubmitting}
              className="w-full btn-primary py-4 mt-2"
            >
              {isSubmitting ? 'Creating account…' : 'Create account'}
            </button>
          </form>

          <p className="mt-6 text-center text-sm text-brand-500">
            Already have an account?{' '}
            <Link to="/login" className="text-brand-950 font-medium hover:underline">
              Sign in
            </Link>
          </p>

          <p className="mt-4 text-center text-xs text-brand-400">
            By creating an account you agree to our{' '}
            <Link to="/terms" className="underline">Terms</Link>
            {' '}and{' '}
            <Link to="/privacy" className="underline">Privacy Policy</Link>.
          </p>
        </div>
      </div>
    </div>
  )
}
