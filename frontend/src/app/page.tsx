"use client"

import { useAuth } from "@/components/auth/auth-provider"
import { useEffect } from "react"
import { useSearchParams } from "next/navigation"

export default function HomePage() {
  const { user, loading } = useAuth()
  const searchParams = useSearchParams()
  const loggedOut = searchParams.get('logged_out')

  // If user just logged out, force a fresh login
  useEffect(() => {
    if (loggedOut === 'true') {
      // Small delay to show logout message, then redirect to login
      setTimeout(() => {
        window.location.href = 'https://crm.itsag1t3.com/login'
      }, 1500)
    }
  }, [loggedOut])

  if (loading) {
    return (
      <div className="min-h-screen flex items-center justify-center bg-background">
        <div className="text-center">
          <div className="animate-spin rounded-full h-12 w-12 border-b-2 border-primary mx-auto mb-4"></div>
          <h1 className="text-2xl font-semibold mb-2">Checking Authentication...</h1>
          <p className="text-muted-foreground">Redirecting you to the appropriate dashboard</p>
        </div>
      </div>
    )
  }

  if (loggedOut === 'true') {
    return (
      <div className="min-h-screen flex items-center justify-center bg-background">
        <div className="text-center">
          <h1 className="text-2xl font-semibold mb-2 text-green-600">✓ Logged Out Successfully</h1>
          <p className="text-muted-foreground">Redirecting to login...</p>
        </div>
      </div>
    )
  }

  if (!user) {
    return (
      <div className="min-h-screen flex items-center justify-center bg-background">
        <div className="text-center">
          <h1 className="text-2xl font-semibold mb-2">Not Authenticated</h1>
          <p className="text-muted-foreground">Redirecting to login...</p>
        </div>
      </div>
    )
  }

  return (
    <div className="min-h-screen flex items-center justify-center bg-background">
      <div className="text-center">
        <h1 className="text-2xl font-semibold mb-2">Welcome!</h1>
        <p className="text-muted-foreground">Redirecting to your dashboard...</p>
      </div>
    </div>
  )
}
