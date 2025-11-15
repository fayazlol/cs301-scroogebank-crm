"use client"

import React, { useEffect, useState } from "react"
import { useRouter, usePathname } from "next/navigation"


const SESSION_TIMEOUT_MS = 30 * 1000 // 30 seconds for testing
const SESSION_START_KEY = "session_start_time"

function getSessionStartTime(): number | null {
  const value = localStorage.getItem(SESSION_START_KEY)
  return value ? parseInt(value, 10) : null
}

function setSessionStartTime(time: number) {
  localStorage.setItem(SESSION_START_KEY, time.toString())
}

function clearSessionStartTime() {
  localStorage.removeItem(SESSION_START_KEY)
}


export function useSessionTimeout() {
  const [showTimeoutModal, setShowTimeoutModal] = useState(false)
  const router = useRouter()
  const pathname = usePathname()
  const timeoutRef = React.useRef<NodeJS.Timeout | null>(null)

  useEffect(() => {
    // If on login page, clear session start time and timer
    if (pathname === "/login" || pathname === "/") {
      clearSessionStartTime()
      setShowTimeoutModal(false)
      if (timeoutRef.current) {
        clearTimeout(timeoutRef.current)
        timeoutRef.current = null
      }
      return
    }

    // If no session start time, set it now
    let sessionStart = getSessionStartTime()
    if (!sessionStart) {
      sessionStart = Date.now()
      setSessionStartTime(sessionStart)
      console.log(`🚀 Session started at ${new Date(sessionStart).toLocaleTimeString()}`)
    } else {
      console.log(`⏳ Existing session started at ${new Date(sessionStart).toLocaleTimeString()}`)
    }

    // Calculate remaining time
    const elapsed = Date.now() - sessionStart
    const remaining = SESSION_TIMEOUT_MS - elapsed
    console.log(`⏱️ Elapsed: ${elapsed}ms, Remaining: ${remaining}ms`)

    if (remaining <= 0) {
      setShowTimeoutModal(true)
      return
    }

    // Set timeout for remaining time
    if (timeoutRef.current) {
      clearTimeout(timeoutRef.current)
    }
    timeoutRef.current = setTimeout(() => {
      setShowTimeoutModal(true)
    }, remaining)

    // Cleanup on unmount
    return () => {
      if (timeoutRef.current) {
        clearTimeout(timeoutRef.current)
        timeoutRef.current = null
      }
    }
  }, [pathname])

  const handleLogout = () => {
    clearSessionStartTime()
    setShowTimeoutModal(false)
    if (timeoutRef.current) {
      clearTimeout(timeoutRef.current)
      timeoutRef.current = null
    }
    router.push("/logout")
  }

  return {
    showTimeoutModal,
    handleLogout,
  }
}
