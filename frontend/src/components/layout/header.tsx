"use client"

import { useState, useEffect } from "react"
import { useAuth } from "@/components/auth/auth-provider"
import { Button } from "@/components/ui/button"
import { LogOut, User } from "lucide-react"
import {
  DropdownMenu,
  DropdownMenuContent,
  DropdownMenuItem,
  DropdownMenuLabel,
  DropdownMenuSeparator,
  DropdownMenuTrigger,
} from "@/components/ui/dropdown-menu"

export function Header() {
  const { user, logout } = useAuth()
  const [mounted, setMounted] = useState(false)

  useEffect(() => {
    setMounted(true)
  }, [])

  if (!user) return null

  return (
    <header className="border-b bg-card relative z-50">
      <div className="flex h-16 items-center px-6 justify-between">
        <div className="flex items-center gap-2">
          <h1 className="text-xl font-bold">Scrooge Global Bank</h1>
          <span className="text-sm text-muted-foreground">CRM System</span>
        </div>

        {mounted && (
          <div className="relative z-[100]">
            <DropdownMenu>
              <DropdownMenuTrigger asChild>
                <Button 
                  variant="ghost" 
                  size="sm" 
                  className="gap-2 cursor-pointer relative z-[100]"
                  type="button"
                  onPointerDown={(e) => {
                    // Ensure pointer events work
                    e.stopPropagation()
                  }}
                >
                  <User className="h-4 w-4" />
                  {user.firstName} {user.lastName}
                </Button>
              </DropdownMenuTrigger>
              <DropdownMenuContent align="end" className="z-[100]">
                <DropdownMenuLabel>
                  <div className="flex flex-col">
                    <span className="font-medium">
                      {user.firstName} {user.lastName}
                    </span>
                    <span className="text-xs text-muted-foreground">{user.email}</span>
                    <span className="text-xs text-muted-foreground capitalize mt-1">Role: {user.role}</span>
                  </div>
                </DropdownMenuLabel>
                <DropdownMenuSeparator />
                <DropdownMenuItem 
                  onSelect={() => {
                    sessionStorage.clear()
                    localStorage.clear()
                    window.location.href = 'https://crm.itsag1t3.com/logout'
                  }} 
                  className="text-destructive cursor-pointer"
                >
                  <LogOut className="h-4 w-4 mr-2" />
                  Sign Out
                </DropdownMenuItem>
              </DropdownMenuContent>
            </DropdownMenu>
          </div>
        )}
      </div>
    </header>
  )
}
