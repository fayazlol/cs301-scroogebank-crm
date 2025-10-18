"use client"

import type React from "react"

import { createContext, useContext, useEffect, useState } from "react"
import { useRouter, usePathname } from "next/navigation"
import { type FrontendUser, getUser, getToken, userToFrontendUser } from "@/lib/auth"
import { authService, type User } from "@/lib/auth-service"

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

  const handleLogout = async () => {
    await authService.logout()
    setUser(null)
    setToken(null)
    router.push("/login")
  }

  useEffect(() => {
    const checkAuth = async () => {
      try {
        const cachedUser = getUser()
        const cachedToken = getToken()

        if (cachedUser && cachedToken) {
          setUser(cachedUser)
          setToken(cachedToken)
          setLoading(false)
          return
        }
        const { user: backendUser, isAuthenticated } = await authService.checkAuth()
        
        if (isAuthenticated && backendUser) {
          const userData = userToFrontendUser(backendUser)
          localStorage.setItem('user', JSON.stringify(userData))
          localStorage.setItem('token', 'cognito-session')
          setUser(userData)
          setToken('cognito-session')
        } else {
          setUser(null)
          setToken(null)
        }
      } catch (error) {
        console.error('Auth check failed:', error)
        setUser(null)
        setToken(null)
      } finally {
        setLoading(false)
      }
    }

    checkAuth()
  }, [])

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
    </AuthContext.Provider>
  )
}
