"use client"

import { useEffect, useState } from "react"
import { useRouter, usePathname } from "next/navigation"

const SESSION_TIMEOUT_MS = 30 * 1000 // 30 seconds for testing

// Global timer state - exists outside of React component lifecycle
let globalTimeoutId: NodeJS.Timeout | null = null
let isTimerActive = false
let sessionCallbacks: Set<() => void> = new Set()

function startGlobalTimer() {
  if (isTimerActive) {
    console.log("Timer already running, skipping initialization")
    return
  }
  
  isTimerActive = true
  console.log("🚀 Starting 30-second global session timer...")
  
  globalTimeoutId = setTimeout(() => {
    console.log("⏰ Session timeout reached - triggering callbacks")
    // Notify all listeners
    sessionCallbacks.forEach(callback => callback())
  }, SESSION_TIMEOUT_MS)
}

function stopGlobalTimer() {
  if (globalTimeoutId) {
    clearTimeout(globalTimeoutId)
    globalTimeoutId = null
  }
  isTimerActive = false
  sessionCallbacks.clear()
  console.log("🛑 Global timer stopped and reset")
}

export function useSessionTimeout() {
  const [showTimeoutModal, setShowTimeoutModal] = useState(false)
  const router = useRouter()
  const pathname = usePathname()

  useEffect(() => {
    // If on login page, stop the global timer
    if (pathname === "/login") {
      stopGlobalTimer()
      setShowTimeoutModal(false)
      return
    }

    // Start global timer if not already running
    startGlobalTimer()

    // Register this component's callback
    const callback = () => {
      setShowTimeoutModal(true)
    }
    sessionCallbacks.add(callback)

    // Cleanup: remove this component's callback (but don't stop the timer)
    return () => {
      sessionCallbacks.delete(callback)
    }
  }, [pathname])

  const handleLogout = () => {
    stopGlobalTimer()
    setShowTimeoutModal(false)
    router.push("/logout")
  }

  return {
    showTimeoutModal,
    handleLogout,
  }
}
