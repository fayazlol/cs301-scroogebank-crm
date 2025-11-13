"use client"

import { useState, useEffect, useRef } from "react"
import { useAuth } from "@/components/auth/auth-provider"
import { Button } from "@/components/ui/button"
import { LogOut, User } from "lucide-react"

export function Header() {
  const { user } = useAuth()
  const [isOpen, setIsOpen] = useState(false)
  const menuRef = useRef<HTMLDivElement>(null)

  useEffect(() => {
    function handleClickOutside(event: MouseEvent) {
      if (menuRef.current && !menuRef.current.contains(event.target as Node)) {
        setIsOpen(false)
      }
    }

    if (isOpen) {
      document.addEventListener('mousedown', handleClickOutside)
    }

    return () => {
      document.removeEventListener('mousedown', handleClickOutside)
    }
  }, [isOpen])

  if (!user) return null

  const handleLogout = () => {
    sessionStorage.clear()
    localStorage.clear()
    window.location.href = 'https://crm.itsag1t3.com/logout'
  }

  return (
    <header className="border-b bg-card relative z-50">
      <div className="flex h-16 items-center px-6 justify-between">
        <div className="flex items-center gap-2">
          <h1 className="text-xl font-bold">Scrooge Global Bank</h1>
          <span className="text-sm text-muted-foreground">CRM System</span>
        </div>

        <div className="relative" ref={menuRef}>
          <Button 
            variant="ghost" 
            size="sm" 
            className="gap-2 cursor-pointer"
            type="button"
            onClick={() => setIsOpen(!isOpen)}
          >
            <User className="h-4 w-4" />
            {user.firstName} {user.lastName}
          </Button>

          {isOpen && (
            <div className="absolute right-0 top-full mt-2 w-56 rounded-md border bg-popover shadow-md z-[100]">
              <div className="p-4 border-b">
                <div className="flex flex-col">
                  <span className="font-medium text-sm">
                    {user.firstName} {user.lastName}
                  </span>
                  <span className="text-xs text-muted-foreground mt-1">{user.email}</span>
                  <span className="text-xs text-muted-foreground capitalize mt-1">Role: {user.role}</span>
                </div>
              </div>
              <div className="p-1">
                <button
                  onClick={handleLogout}
                  className="w-full flex items-center gap-2 px-2 py-1.5 text-sm text-destructive hover:bg-destructive/10 rounded-sm cursor-pointer transition-colors"
                >
                  <LogOut className="h-4 w-4" />
                  Sign Out
                </button>
              </div>
            </div>
          )}
        </div>
      </div>
    </header>
  )
}
