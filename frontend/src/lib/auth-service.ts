import config from "./config"

export interface User {
  email: string
  family_name?: string
  given_name?: string
  sub?: string
  id?: string
  preferred_username?: string
  username?: string
  group?: string
  role?: string
}

export interface AuthResponse {
  user: User | null
  isAuthenticated: boolean
}

class AuthService {
  private backendUrl = 'https://crm.itsag1t3.com/'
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
      const response = await fetch(`${this.backendUrl}/api/auth/status`, {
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
      // Set the logout flag and some metadata
      sessionStorage.setItem('logging_out', 'true')
      sessionStorage.setItem('logout_time', Date.now().toString())
      

      localStorage.clear()
      
      // Clear cookies on frontend domain
      document.cookie.split(";").forEach(function(c) { 
        document.cookie = c.replace(/^ +/, "").replace(/=.*/, "=;expires=" + new Date().toUTCString() + ";path=/")
      })
      
      window.location.href = `${this.backendUrl}/logout`
    } catch (error) {
      console.error('Logout failed:', error)
      window.location.href = `${this.backendUrl}/logout`
    }
  }
  // async logout(): Promise<void> {
  //   try {
  //     const response = await fetch(`${this.backendUrl}/logout`, {
  //       method: 'GET',
  //       credentials: 'include',
  //     })
      
  //     if (response.ok) {
  //       const data = await response.json()
  //       console.log('Logout successful:', data.message)
        
  //       // Clear local storage first
  //       localStorage.removeItem('user')
  //       localStorage.removeItem('token')
        
  //       // If backend provides a Cognito logout URL, redirect to it
  //       if (data.logout_url) {
  //         window.location.href = data.logout_url
  //         return
  //       }
  //     } else {
  //       console.warn('Logout response not ok:', response.status)
  //     }
  //   } catch (error) {
  //     console.error('Logout failed:', error)
  //   } finally {
  //     // Always clear local storage regardless of backend response
  //     localStorage.removeItem('user')
  //     localStorage.removeItem('token')
  //   }
  // }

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
    if (!user) return false
    const role = user.group || user.role
    if (!role) return false
    return role.toLowerCase() === requiredRole.toLowerCase()
  }
}

export const authService = new AuthService()