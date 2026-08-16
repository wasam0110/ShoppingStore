import { useState } from 'react'
import { supabase } from '@/lib/supabase'
import { useAuth } from '@/context/AuthContext'

export default function AccountSecurity() {
  const { profile } = useAuth()
  const [emailSent, setEmailSent] = useState(false)
  const [loading, setLoading] = useState(false)

  const handlePasswordReset = async () => {
    if (!profile?.email) return
    setLoading(true)
    try {
      await supabase.auth.resetPasswordForEmail(profile.email, {
        redirectTo: `${window.location.origin}/reset-password`,
      })
      setEmailSent(true)
    } finally {
      setLoading(false)
    }
  }

  return (
    <div>
      <h1 className="font-serif text-2xl font-semibold text-brand-950 mb-6">Security</h1>
      <div className="max-w-md space-y-6">
        <div className="border border-brand-100 p-5">
          <h2 className="font-medium text-brand-950 mb-1 text-sm">Password</h2>
          <p className="text-xs text-brand-400 mb-4">We'll email you a secure link to reset your password.</p>
          {emailSent ? (
            <p className="text-sm text-green-600">Password reset email sent. Check your inbox.</p>
          ) : (
            <button onClick={handlePasswordReset} disabled={loading} className="btn-secondary px-5 py-2 text-sm">
              {loading ? 'Sending…' : 'Send password reset email'}
            </button>
          )}
        </div>
        <div className="border border-brand-100 p-5">
          <h2 className="font-medium text-brand-950 mb-1 text-sm">Account email</h2>
          <p className="text-sm text-brand-600">{profile?.email}</p>
          <p className="text-xs text-brand-400 mt-1">To change your email, contact support.</p>
        </div>
      </div>
    </div>
  )
}
