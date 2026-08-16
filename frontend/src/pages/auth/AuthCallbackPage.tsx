/**
 * OAuth callback page — handles Supabase Auth redirect after Google OAuth.
 * Supabase automatically parses the URL hash and sets the session.
 */
import { useEffect } from 'react'
import { useNavigate } from 'react-router-dom'
import { supabase } from '@/lib/supabase'

export default function AuthCallbackPage() {
  const navigate = useNavigate()

  useEffect(() => {
    supabase.auth.getSession().then(({ data: { session } }) => {
      if (session) {
        navigate('/account', { replace: true })
      } else {
        navigate('/login?error=auth_failed', { replace: true })
      }
    })
  }, [navigate])

  return (
    <div className="min-h-screen flex items-center justify-center">
      <div className="text-center">
        <div className="w-8 h-8 border-2 border-brand-950 border-t-transparent rounded-full animate-spin mx-auto mb-4" />
        <p className="text-sm text-brand-500">Completing sign-in…</p>
      </div>
    </div>
  )
}
