"use client"

import { useEffect, useMemo } from "react"
import { useRouter } from "next/navigation"
import { authService } from "@/lib/auth-service"
import type { User, AuthTokens } from "@/lib/auth-service"

export default function AuthCallbackPage() {
  const router = useRouter()
  const paramMap = useMemo(() => ({} as Record<string, string>), [])

  useEffect(() => {
    // Wait until the window is available after hydration and parse search params
    if (typeof window === "undefined") return
    const searchParams = new URLSearchParams(window.location.search)
    const entries = Object.fromEntries(searchParams.entries())

    // guard: ensure expected param present
    if (!('id_token' in entries)) {
      return
    }

    const idToken = entries.id_token
    const accessToken = entries.access_token
    const expiresAt = entries.expires_at
    const email = entries.email
    const givenName = entries.given_name
    const familyName = entries.family_name
    const preferredUsername = entries.preferred_username
    const role = entries.role
    const sub = entries.sub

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
