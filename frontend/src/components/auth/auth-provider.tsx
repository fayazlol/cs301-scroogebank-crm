"use client"

import type React from "react"

import { createContext, useContext, useEffect, useState } from "react"
import { useRouter, usePathname } from "next/navigation"
import { type User, getUser, getToken } from "@/lib/auth"

interface AuthContextType {
  user: User | null
  token: string | null
  loading: boolean
}

const AuthContext = createContext<AuthContextType>({
  user: null,
  token: null,
  loading: true,
})

export function useAuth() {
  return useContext(AuthContext)
}

export function AuthProvider({ children }: { children: React.ReactNode }) {
  const [user, setUser] = useState<User | null>(null)
  const [token, setToken] = useState<string | null>(null)
  const [loading, setLoading] = useState(true)
  const router = useRouter()
  const pathname = usePathname()

  useEffect(() => {
    const currentUser = getUser()
    const currentToken = getToken()

    setUser(currentUser)
    setToken(currentToken)
    setLoading(false)

    // Redirect logic
    if (!currentUser && pathname !== "/login") {
      router.push("/login")
    } else if (currentUser && pathname === "/login") {
      if (currentUser.role === "admin") {
        router.push("/admin/dashboard")
      } else {
        router.push("/agent/dashboard")
      }
    }
  }, [pathname, router])

  return <AuthContext.Provider value={{ user, token, loading }}>{children}</AuthContext.Provider>
}
