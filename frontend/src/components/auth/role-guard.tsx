"use client"

import { useEffect } from "react"
import { useRouter } from "next/navigation"
import { useAuth } from "./auth-provider"

interface RoleGuardProps {
  children: React.ReactNode
  requiredRole: "admin" | "agent"
  fallbackUrl?: string
}

export function RoleGuard({ children, requiredRole, fallbackUrl }: RoleGuardProps) {
  const { user, loading } = useAuth()
  const router = useRouter()

  useEffect(() => {
    if (loading) return

    if (!user) {
      router.push("/login")
      return
    }

    if (user.role !== requiredRole) {
      // Redirect to appropriate dashboard based on user's actual role
      const dashboardUrl = user.role === "admin" ? "/admin/dashboard" : "/agent/dashboard"
      router.push(fallbackUrl || dashboardUrl)
      return
    }
  }, [user, loading, requiredRole, router, fallbackUrl])

  // Show loading while checking authentication
  if (loading) {
    return (
      <div className="min-h-screen flex items-center justify-center bg-background">
        <div className="text-center">
          <div className="animate-spin rounded-full h-12 w-12 border-b-2 border-primary mx-auto mb-4"></div>
          <h1 className="text-2xl font-semibold mb-2">Checking Access...</h1>
          <p className="text-muted-foreground">Verifying your permissions</p>
        </div>
      </div>
    )
  }

  // Don't render children if user doesn't have required role
  if (!user || user.role !== requiredRole) {
    return null
  }

  return <>{children}</>
}
