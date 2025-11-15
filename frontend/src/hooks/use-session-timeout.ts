"use client"

import { useEffect, useState, useRef } from "react"
import { useRouter, usePathname } from "next/navigation"

const SESSION_TIMEOUT_MS = 1 * 60 * 1000 // 55 minutes in milliseconds

export function useSessionTimeout() {
  const [showTimeoutModal, setShowTimeoutModal] = useState(false)
  const router = useRouter()
  const pathname = usePathname()
  const timeoutIdRef = useRef<NodeJS.Timeout | null>(null)
  const sessionStartTimeRef = useRef<number | null>(null)

  useEffect(() => {
    // Don't start timer on login page
    if (pathname === "/login") {
      // Clear any existing timeout if user goes back to login
      if (timeoutIdRef.current) {
        clearTimeout(timeoutIdRef.current)
        timeoutIdRef.current = null
        sessionStartTimeRef.current = null
      }
      return
    }

    // If modal is already showing, don't restart timer
    if (showTimeoutModal) {
      return
    }

    // If session hasn't started yet, start it now
    if (!sessionStartTimeRef.current) {
      sessionStartTimeRef.current = Date.now()
      
      // Set timeout for 55 minutes from now
      timeoutIdRef.current = setTimeout(() => {
        setShowTimeoutModal(true)
      }, SESSION_TIMEOUT_MS)
    } else {
      // Session already started, calculate remaining time
      const elapsed = Date.now() - sessionStartTimeRef.current
      const remaining = SESSION_TIMEOUT_MS - elapsed

      if (remaining <= 0) {
        // Time already expired
        setShowTimeoutModal(true)
      } else if (!timeoutIdRef.current) {
        // Re-create timeout with remaining time (shouldn't normally happen, but defensive)
        timeoutIdRef.current = setTimeout(() => {
          setShowTimeoutModal(true)
        }, remaining)
      }
    }

    // Cleanup only on unmount, not on pathname changes
    return () => {
      // Don't clear the timeout on pathname changes - only on unmount
      // The timeout should persist across navigation
    }
  }, [pathname, showTimeoutModal])

  const handleLogout = () => {
    // Clear timeout and reset session
    if (timeoutIdRef.current) {
      clearTimeout(timeoutIdRef.current)
      timeoutIdRef.current = null
    }
    sessionStartTimeRef.current = null
    setShowTimeoutModal(false)
    router.push("/logout")
  }

  return {
    showTimeoutModal,
    handleLogout,
  }
}
