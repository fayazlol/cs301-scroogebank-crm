"use client"

import type React from "react"

import { createContext, useContext, useEffect, useState } from "react"
import { useRouter, usePathname } from "next/navigation"
import { type FrontendUser, getToken, userToFrontendUser } from "@/lib/auth"
import { authService, type User } from "@/lib/auth-service"
import { useSessionTimeout } from "@/hooks/use-session-timeout"
import { SessionTimeoutModal } from "@/components/auth/session-timeout-modal"

interface AuthContextType {
  user: FrontendUser | null
  token: string | null
  loading: boolean
  logout: () => Promise<void>
}

const AuthContext = createContext<AuthContextType>({
  user: null,
  token: null,
  loading: true,
  logout: async () => {},
})

export function useAuth() {
  return useContext(AuthContext)
}

export function AuthProvider({ children }: { children: React.ReactNode }) {
  const [user, setUser] = useState<FrontendUser | null>(null)
  const [token, setToken] = useState<string | null>(null)
  const [loading, setLoading] = useState(true)
  const router = useRouter()
  const pathname = usePathname()
  const { showTimeoutModal, handleLogout: handleTimeoutLogout } = useSessionTimeout()

  const handleLogout = async () => {
    try {
      // Clear all application state
      setUser(null)
      setToken(null)
      localStorage.clear()
      sessionStorage.clear()
      
      // Set a flag to prevent auto-login after logout
      sessionStorage.setItem('logging_out', 'true')
      
      await authService.logout()
    } catch (error) {
      console.error('Logout failed:', error)
      router.push('/login')
    }
  }

  useEffect(() => {
    const checkAuth = async () => {
      try {
        if (pathname !== "/login") {
          const { user: backendUser, isAuthenticated } = await authService.checkAuth()
          
          if (isAuthenticated && backendUser) {
            const userData = userToFrontendUser(backendUser)
            localStorage.setItem('user', JSON.stringify(userData))
            localStorage.removeItem('token')
            setUser(userData)
            const resolvedToken = getToken()
            if (resolvedToken) {
              setToken(resolvedToken)
            } else {
              setToken(null)
            }
          } else {
            // Backend says not authenticated, clear everything
            localStorage.removeItem('user')
            localStorage.removeItem('token')
            setUser(null)
            setToken(null)
          }
        } else {
          // On login page, clear auth state
          localStorage.removeItem('user')
          localStorage.removeItem('token')
          setUser(null)
          setToken(null)
        }
      } catch (error) {
        console.error('Auth check failed:', error)
        // On error, clear everything
        localStorage.removeItem('user')
        localStorage.removeItem('token')
        setUser(null)
        setToken(null)
      } finally {
        setLoading(false)
      }
    }

    checkAuth()
  }, [pathname])

  useEffect(() => {
    if (loading) return
    
    if (pathname === "/") {
      if (!user) {
        router.push("/login")
      } else {
        const dashboardUrl = authService.getDashboardUrl(user.role)
        router.push(dashboardUrl)
      }
    } else if (!user && pathname !== "/login") {
      router.push("/login")
    } else if (user && pathname === "/login") {
      const dashboardUrl = authService.getDashboardUrl(user.role)
      router.push(dashboardUrl)
    }
  }, [user, pathname, router, loading])

  return (
    <AuthContext.Provider value={{ user, token, loading, logout: handleLogout }}>
      {children}
      <SessionTimeoutModal open={showTimeoutModal} onLogout={handleTimeoutLogout} />
    </AuthContext.Provider>
  )
}
