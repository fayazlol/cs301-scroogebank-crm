export interface User {
  id: string
  email: string
  firstName: string
  lastName: string
  role: "admin" | "agent"
}

export function getUser(): User | null {
  if (typeof window === "undefined") return null

  const userStr = localStorage.getItem("user")
  if (!userStr) return null

  try {
    return JSON.parse(userStr)
  } catch {
    return null
  }
}

export function getToken(): string | null {
  if (typeof window === "undefined") return null
  return localStorage.getItem("token")
}

export function logout() {
  localStorage.removeItem("user")
  localStorage.removeItem("token")
  window.location.href = "/login"
}

export function isAuthenticated(): boolean {
  return !!getToken()
}

export function requireAuth(role?: "admin" | "agent") {
  const user = getUser()

  if (!user) {
    window.location.href = "/login"
    return false
  }

  if (role && user.role !== role) {
    window.location.href = "/login"
    return false
  }

  return true
}
