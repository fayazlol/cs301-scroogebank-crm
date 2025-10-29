"use client"

import { useEffect, useMemo } from "react"
import { useRouter, useSearchParams } from "next/navigation"
import { authService } from "@/lib/auth-service"
import type { User, AuthTokens } from "@/lib/auth-service"

export default function AuthCallbackPage() {
  const router = useRouter()
  const searchParams = useSearchParams()
  const paramMap = useMemo(() => Object.fromEntries(searchParams.entries()), [searchParams])

  useEffect(() => {
    // Wait until query parameters are available after hydration
    if (!('id_token' in paramMap)) {
      return
    }

    const idToken = paramMap.id_token
    const accessToken = paramMap.access_token
    const expiresAt = paramMap.expires_at
    const email = paramMap.email
    const givenName = paramMap.given_name
    const familyName = paramMap.family_name
    const preferredUsername = paramMap.preferred_username
    const role = paramMap.role
    const sub = paramMap.sub

    if (!idToken || !email || !role) {
      console.error("Missing required authentication parameters in callback", {
        hasIdToken: Boolean(idToken),
        hasEmail: Boolean(email),
        hasRole: Boolean(role),
      })
      router.replace("/login?error=auth_callback")
      return
    }

    const user: User = {
      email,
      given_name: givenName || undefined,
      family_name: familyName || undefined,
      sub: sub || "",
      preferred_username: preferredUsername || undefined,
      group: role,
    }

    const tokens: AuthTokens = {
      id_token: idToken,
      access_token: accessToken,
      expires_at: expiresAt ? Number(expiresAt) : null,
    }

    localStorage.setItem("user", JSON.stringify(user))
    localStorage.setItem("token", idToken)
    localStorage.setItem("tokens", JSON.stringify(tokens))
    sessionStorage.removeItem("logging_out")
    sessionStorage.removeItem("logout_time")

    const destination = authService.getDashboardUrl(role)
    router.replace(destination)
  }, [router, paramMap])

  return (
    <div className="min-h-screen flex items-center justify-center">
      <p className="text-muted-foreground">Completing sign-in…</p>
    </div>
  )
}
