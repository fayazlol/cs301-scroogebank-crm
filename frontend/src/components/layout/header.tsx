"use client"

import { useState, useEffect, useRef } from "react"
import { useAuth } from "@/components/auth/auth-provider"
import { Button } from "@/components/ui/button"
import { LogOut, User, Menu, X } from "lucide-react"

interface HeaderProps {
  onMenuToggle?: () => void
  isMenuOpen?: boolean
}

export function Header({ onMenuToggle, isMenuOpen = false }: HeaderProps) {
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
      <div className="flex h-14 sm:h-16 items-center px-3 sm:px-6 justify-between">
        <div className="flex items-center gap-2 sm:gap-3">
          {/* Mobile Menu Button */}
          {onMenuToggle && (
            <Button
              variant="ghost"
              size="icon"
              className="md:hidden cursor-pointer flex-shrink-0"
              onClick={onMenuToggle}
              aria-label="Toggle menu"
              type="button"
            >
              {isMenuOpen ? <X className="h-5 w-5" /> : <Menu className="h-5 w-5" />}
            </Button>
          )}
          
          <div className="flex items-center gap-1 sm:gap-2">
            <h1 className="text-base sm:text-xl font-bold truncate">Scrooge Global Bank</h1>
            <span className="hidden sm:inline text-sm text-muted-foreground">CRM System</span>
          </div>
        </div>

        <div className="relative" ref={menuRef}>
          <Button 
            variant="ghost" 
            size="sm" 
            className="gap-1 sm:gap-2 cursor-pointer"
            type="button"
            onClick={() => setIsOpen(!isOpen)}
          >
            <User className="h-4 w-4 flex-shrink-0" />
            <span className="hidden sm:inline">{user.firstName} {user.lastName}</span>
            <span className="sm:hidden">{user.firstName?.charAt(0)}{user.lastName?.charAt(0)}</span>
          </Button>

          {isOpen && (
            <>
              {/* Backdrop for mobile */}
              <div
                className="fixed inset-0 z-40 md:hidden"
                onClick={() => setIsOpen(false)}
              />
              <div className="absolute right-0 top-full mt-2 w-56 rounded-md border bg-popover shadow-md z-[100]">
                <div className="p-4 border-b">
                  <div className="flex flex-col">
                    <span className="font-medium text-sm">
                      {user.firstName} {user.lastName}
                    </span>
                    <span className="text-xs text-muted-foreground mt-1 truncate">{user.email}</span>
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
            </>
          )}
        </div>
      </div>
    </header>
  )
}
