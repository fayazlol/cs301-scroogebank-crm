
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
      const response = await fetch('http://localhost:5234/api/auth/status', {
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

  /**
   * Returns the current user's group as a lowercase string (e.g., "admin" | "agent").
   */
  async getUserGroup(): Promise<string | undefined> {
    const { user } = await this.checkAuth()
    return user?.group?.toLowerCase()
  }

  /**
   * Wrapper around fetch that automatically adds the X-User-Group header.
   * Note: For security, backend services should still derive authorization from JWTs;
   * this header is a convenience hint.
   */
  async fetchWithUserGroup(input: RequestInfo | URL, init?: RequestInit): Promise<Response> {
    const group = await this.getUserGroup()

    const mergedHeaders = new Headers(init?.headers || {})
    if (group) {
      mergedHeaders.set('X-User-Group', group)
    }

    return fetch(input, {
      ...init,
      credentials: init?.credentials ?? 'include',
      headers: mergedHeaders,
    })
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
    if (!user || !user.group) return false
    return user.group.toLowerCase() === requiredRole.toLowerCase()
  }
}

export const authService = new AuthService()
