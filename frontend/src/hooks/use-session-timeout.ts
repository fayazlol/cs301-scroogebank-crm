"use client"

import { useEffect, useState } from "react"
import { useRouter, usePathname } from "next/navigation"

const SESSION_TIMEOUT_MS = 30 * 1000 // 30 seconds for testing

// Global timer state - exists outside of React component lifecycle
let globalTimeoutId: NodeJS.Timeout | null = null
let globalModalSetter: ((show: boolean) => void) | null = null

function startGlobalTimer() {
  console.log(`🔍 Checking timer state: globalTimeoutId = ${globalTimeoutId}`)
  
  if (globalTimeoutId !== null) {
    console.log("⏭️ Timer already running, skipping initialization")
    return
  }
  
  const startTime = new Date().toLocaleTimeString()
  console.log(`🚀 Starting 30-second global session timer at ${startTime}`)
  
  globalTimeoutId = setTimeout(() => {
    const endTime = new Date().toLocaleTimeString()
    console.log(`⏰ Session timeout reached at ${endTime}`)
    if (globalModalSetter) {
      console.log("📞 Triggering modal display")
      globalModalSetter(true)
    } else {
      console.error("❌ No modal setter registered!")
    }
  }, SESSION_TIMEOUT_MS)
  
  console.log(`✅ Timer set! globalTimeoutId = ${globalTimeoutId}`)
}

function stopGlobalTimer() {
  if (globalTimeoutId) {
    clearTimeout(globalTimeoutId)
    globalTimeoutId = null
  }
  globalModalSetter = null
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

    console.log("✅ Not on login page, registering modal setter and starting timer")
    
    // Register the modal setter globally (only one instance needed)
    globalModalSetter = setShowTimeoutModal
    
    // Start global timer if not already running
    startGlobalTimer()

    // No cleanup needed - timer persists across navigation
    return () => {
      console.log("🧹 Component cleanup (modal setter remains active)")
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
