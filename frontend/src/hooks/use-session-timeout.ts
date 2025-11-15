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
    console.log("⏭️ Timer already running, skipping initialization")
    return
  }
  
  isTimerActive = true
  const startTime = new Date().toLocaleTimeString()
  console.log(`🚀 Starting 30-second global session timer at ${startTime}`)
  
  globalTimeoutId = setTimeout(() => {
    const endTime = new Date().toLocaleTimeString()
    console.log(`⏰ Session timeout reached at ${endTime} - triggering ${sessionCallbacks.size} callbacks`)
    // Notify all listeners
    sessionCallbacks.forEach(callback => {
      console.log("📞 Calling callback...")
      callback()
    })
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
    console.log(`🔄 useSessionTimeout effect running, pathname: ${pathname}`)
    
    // If on login page, stop the global timer
    if (pathname === "/login" || pathname === "/") {
      console.log("🏠 On login/home page, stopping timer")
      stopGlobalTimer()
      setShowTimeoutModal(false)
      return
    }

    console.log("✅ Not on login page, starting timer if needed")
    // Start global timer if not already running
    startGlobalTimer()

    // Register this component's callback
    const callback = () => {
      console.log("🚨 Callback triggered! Setting modal to true")
      setShowTimeoutModal(true)
    }
    sessionCallbacks.add(callback)
    console.log(`📝 Callback registered. Total callbacks: ${sessionCallbacks.size}`)

    // Cleanup: remove this component's callback (but don't stop the timer)
    return () => {
      console.log("🧹 Cleaning up callback")
      sessionCallbacks.delete(callback)
    }
  }, [pathname])

  const handleLogout = () => {
    console.log("👋 Handling logout")
    stopGlobalTimer()
    setShowTimeoutModal(false)
    router.push("/logout")
  }

  return {
    showTimeoutModal,
    handleLogout,
  }
}
