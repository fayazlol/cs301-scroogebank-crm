"use client"

import { useEffect } from "react"
import { authService } from "@/lib/auth-service"

export default function LoginPage() {
  useEffect(() => {
    authService.login()
  }, [])

  return (
    <div className="min-h-screen flex items-center justify-center bg-gradient-to-br from-slate-50 to-slate-100">
      <div className="w-full max-w-md text-center">
        <div className="mb-8">
          <h1 className="text-3xl font-bold text-foreground mb-2">Scrooge Global Bank</h1>
          <p className="text-muted-foreground">Customer Relationship Management System</p>
        </div>
        <div className="bg-white rounded-lg shadow-lg p-8">
          <div className="animate-spin rounded-full h-12 w-12 border-b-2 border-primary mx-auto mb-4"></div>
          <h2 className="text-xl font-semibold mb-2">Redirecting to Login...</h2>
          <p className="text-muted-foreground">You will be redirected to our secure authentication system</p>
        </div>
      </div>
    </div>
  )
}
