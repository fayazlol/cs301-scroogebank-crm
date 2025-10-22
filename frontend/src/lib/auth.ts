import { User, authService } from './auth-service'

// Frontend User interface 
export interface FrontendUser {
  id: string
  email: string
  firstName: string
  lastName: string
  role: "admin" | "agent"
  username: string
}

// Convert backend User in users/models.py to FrontendUser interface
export function userToFrontendUser(user: User): FrontendUser {
  return {
    id: user.sub,
    email: user.email,
    firstName: user.given_name || '',
    lastName: user.family_name || '',
    role: user.group?.toLowerCase() as "admin" | "agent" || 'agent',
    username: user.preferred_username || ''
  }
}

export function getUser(): FrontendUser | null {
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
  if (typeof window === "undefined") return
  authService.logout()
}

export function isAuthenticated(): boolean {
  return !!getToken()
}

//legacy stuff
// export function requireAuth(role?: "admin" | "agent") {
//   const user = getUser()

//   if (!user) {
//     // Don't redirect here - let AuthProvider handle it
//     return false
//   }

//   if (role && user.role !== role) {
//     // Don't redirect here - let AuthProvider handle it
//     return false
//   }

//   return true
// }

// check authentication and redirect
export async function checkAuthAndRedirect(): Promise<void> {
  try {
    const { user, isAuthenticated } = await authService.checkAuth()
    
    if (isAuthenticated && user) {
      // Store user in localStorage
      const userData = userToFrontendUser(user)
      localStorage.setItem('user', JSON.stringify(userData))
      
      // Redirect based on user group
      const dashboardUrl = authService.getDashboardUrl(user.group)
      window.location.href = dashboardUrl
    } else {
      // Not authenticated, redirect to login
      window.location.href = '/login'
    }
  } catch (error) {
    console.error('Auth check failed:', error)
    window.location.href = '/login'
  }
}
