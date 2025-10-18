
export interface User {
  email: string
  family_name?: string
  given_name?: string
  sub: string
  preferred_username?: string
  group?: string
}

export interface AuthResponse {
  user: User | null
  isAuthenticated: boolean
}

class AuthService {
  private backendUrl = 'http://localhost:5234'
  private authCheckPromise: Promise<AuthResponse> | null = null

  /*Check if user is authenticated by calling frontend API*/
  async checkAuth(): Promise<AuthResponse> {
    if (this.authCheckPromise) {
      return this.authCheckPromise
    }

    this.authCheckPromise = this.performAuthCheck()
    
    try {
      const result = await this.authCheckPromise
      return result
    } finally {
      this.authCheckPromise = null
    }
  }

  private async performAuthCheck(): Promise<AuthResponse> {
    try {
      const response = await fetch('/api/auth/status', {
        method: 'GET',
        credentials: 'include', 
        headers: {
          'Content-Type': 'application/json',
        },
      })

      if (!response.ok) {
        return { user: null, isAuthenticated: false }
      }

      const data = await response.json()
      return {
        user: data.user,
        isAuthenticated: data.authenticated
      }
    } catch (error) {
      console.error('Auth check failed:', error)
      return { user: null, isAuthenticated: false }
    }
  }

  /*login user by calling cognito login url*/
  async login(): Promise<void> {
    window.location.href = `${this.backendUrl}/login`
  }

  /*logout user by calling backend logout endpoint*/
  async logout(): Promise<void> {
    try {
      await fetch(`${this.backendUrl}/logout`, {
        method: 'GET',
        credentials: 'include',
      })
    } catch (error) {
      console.error('Logout failed:', error)
    }
    localStorage.removeItem('user')
    localStorage.removeItem('token')
  }

  /*Get user dashboard URL based on user group*/
  getDashboardUrl(group?: string): string {
    if (group === 'admin') {
      return '/admin/dashboard'
    } else if (group === 'agent') {
      return '/agent/dashboard'
    }
    return '/login'
  }

  /**
   * Check if user has required role
   */
  hasRole(user: User | null, requiredRole: 'admin' | 'agent'): boolean {
    if (!user || !user.group) return false
    return user.group.toLowerCase() === requiredRole.toLowerCase()
  }
}

export const authService = new AuthService()
