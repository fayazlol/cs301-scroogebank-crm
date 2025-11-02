import { User, authService } from './auth-service'

function readCookie(name: string): string | null {
  if (typeof document === "undefined") return null
  const encodedName = `${encodeURIComponent(name)}=`
  const parts = document.cookie.split(';')
  for (const part of parts) {
    const trimmed = part.trim()
    if (trimmed.startsWith(encodedName)) {
      return decodeURIComponent(trimmed.substring(encodedName.length))
    }
  }
  return null
}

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
  // Normalize Cognito and backend-specific keys so UI always has a consistent shape
  const id = user.sub || user.id || ''
  const role = (user.group || user.role || 'agent').toLowerCase() as 'admin' | 'agent'
  const username = user.preferred_username || user.username || ''

  return {
    id,
    email: user.email,
    firstName: user.given_name || '',
    lastName: user.family_name || '',
    role,
    username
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
  return readCookie('cognito_access_token_client') || readCookie('cognito_access_token')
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
  const dashboardRole = user.group || user.role
  const dashboardUrl = authService.getDashboardUrl(dashboardRole?.toLowerCase())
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
