"use client"

import { useEffect, useState } from "react"
import { useRouter, usePathname } from "next/navigation"

const SESSION_TIMEOUT_MS = 55 * 2 * 1000 // 55 minutes in milliseconds

export function useSessionTimeout() {
  const [showTimeoutModal, setShowTimeoutModal] = useState(false)
  const router = useRouter()
  const pathname = usePathname()

  useEffect(() => {
    // Don't start timer on login page or if already showing modal
    if (pathname === "/login" || showTimeoutModal) {
      return
    }

    // Set timeout for 55 minutes
    const timeoutId = setTimeout(() => {
      setShowTimeoutModal(true)
    }, SESSION_TIMEOUT_MS)

    // Cleanup timeout on unmount or when dependencies change
    return () => {
      clearTimeout(timeoutId)
    }
  }, [pathname, showTimeoutModal])

  const handleLogout = () => {
    setShowTimeoutModal(false)
    router.push("/logout")
  }

  return {
    showTimeoutModal,
    handleLogout,
  }
}
