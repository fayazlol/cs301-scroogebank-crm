"use client"

import { useEffect, useState, useRef } from "react"
import { useRouter, usePathname } from "next/navigation"

const SESSION_TIMEOUT_MS = 1 * 60 * 1000 // 55 minutes in milliseconds

export function useSessionTimeout() {
  const [showTimeoutModal, setShowTimeoutModal] = useState(false)
  const router = useRouter()
  const pathname = usePathname()
  const timeoutIdRef = useRef<NodeJS.Timeout | null>(null)
  const isInitializedRef = useRef(false)

  useEffect(() => {
    // Don't start timer on login page
    if (pathname === "/login") {
      // Reset everything when on login page
      if (timeoutIdRef.current) {
        clearTimeout(timeoutIdRef.current)
        timeoutIdRef.current = null
      }
      isInitializedRef.current = false
      return
    }

    // Only initialize the timer ONCE when user first leaves login page
    if (!isInitializedRef.current) {
      isInitializedRef.current = true
      
      console.log("Starting 55-minute session timer...")
      timeoutIdRef.current = setTimeout(() => {
        console.log("Session timeout reached - showing modal")
        setShowTimeoutModal(true)
      }, SESSION_TIMEOUT_MS)
    }

    // Don't cleanup on pathname changes - timer should persist
  }, [pathname])

  // Separate effect for modal state to prevent timer restart
  useEffect(() => {
    return () => {
      // Only cleanup on full unmount
      if (timeoutIdRef.current) {
        clearTimeout(timeoutIdRef.current)
      }
    }
  }, [])

  const handleLogout = () => {
    // Clear timeout and reset
    if (timeoutIdRef.current) {
      clearTimeout(timeoutIdRef.current)
      timeoutIdRef.current = null
    }
    isInitializedRef.current = false
    setShowTimeoutModal(false)
    router.push("/logout")
  }

  return {
    showTimeoutModal,
    handleLogout,
  }
}
