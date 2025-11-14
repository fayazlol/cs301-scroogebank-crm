"use client"

import { usePathname, useRouter } from "next/navigation"
import { useEffect, useRef } from "react"
import { cn } from "@/lib/utils"
import { Button } from "@/components/ui/button"
import { LayoutDashboard, Users, ArrowRightLeft, CreditCard, ListChecks } from "lucide-react"
import { useAuth } from "@/components/auth/auth-provider"

interface SidebarProps {
  isOpen?: boolean
  onClose?: () => void
}

export function Sidebar({ isOpen = false, onClose }: SidebarProps) {
  const pathname = usePathname()
  const router = useRouter()
  const { user } = useAuth()
  const prevPathnameRef = useRef<string>(pathname)

  // Close sidebar when route changes on mobile (only when pathname actually changes)
  useEffect(() => {
    // Only close if pathname actually changed (not on initial mount)
    if (prevPathnameRef.current !== pathname && isOpen && onClose) {
      onClose()
    }
    prevPathnameRef.current = pathname
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [pathname]) // Only depend on pathname, not isOpen or onClose

  // Prevent body scroll when sidebar is open on mobile
  useEffect(() => {
    if (isOpen) {
      // Lock body scroll on mobile
      document.body.style.overflow = 'hidden'
    } else {
      // Restore body scroll
      document.body.style.overflow = ''
    }
    
    return () => {
      // Cleanup: restore scroll on unmount
      document.body.style.overflow = ''
    }
  }, [isOpen])

  if (!user) return null

  const adminRoutes = [
    {
      label: "Dashboard",
      icon: LayoutDashboard,
      href: "/admin/dashboard",
    },
    {
      label: "User Management",
      icon: Users,
      href: "/admin/users",
    },
  ]

  const agentRoutes = [
    {
      label: "Dashboard",
      icon: LayoutDashboard,
      href: "/agent/dashboard",
    },
    {
      label: "Clients",
      icon: Users,
      href: "/agent/clients",
    },
    {
      label: "Accounts",
      icon: CreditCard,
      href: "/agent/accounts",
    },
    {
      label: "Transactions",
      icon: ListChecks,
      href: "/agent/transactions",
    },
  ]

  const routes = user.role === "admin" ? adminRoutes : agentRoutes

  return (
    <>
      {/* Mobile backdrop */}
      {isOpen && onClose && (
        <div
          className="fixed inset-0 bg-black/50 z-40 md:hidden"
          onClick={(e) => {
            e.stopPropagation()
            if (onClose) onClose()
          }}
          aria-hidden="true"
        />
      )}
      
      {/* Sidebar */}
      <aside
        className={cn(
          "fixed md:static top-14 sm:top-16 md:top-0 left-0 z-50 md:z-auto",
          "w-64 border-r bg-card shadow-lg md:shadow-none",
          "h-[calc(100vh-3.5rem)] sm:h-[calc(100vh-4rem)] md:h-[calc(100vh-4rem)]",
          "transform transition-transform duration-300 ease-in-out",
          "md:translate-x-0",
          isOpen ? "translate-x-0" : "-translate-x-full md:translate-x-0",
          "pointer-events-auto"
        )}
        aria-label="Navigation sidebar"
        onClick={(e) => e.stopPropagation()}
      >
        <div className="p-3 sm:p-4 space-y-1 sm:space-y-2 h-full overflow-y-auto relative z-10">
          {routes.map((route) => (
            <Button
              key={route.href}
              variant={pathname === route.href ? "secondary" : "ghost"}
              className={cn(
                "w-full justify-start cursor-pointer relative z-10",
                "text-sm sm:text-base",
                pathname === route.href && "bg-secondary"
              )}
              onClick={(e) => {
                e.stopPropagation()
                router.push(route.href)
                if (onClose) onClose()
              }}
              type="button"
            >
              <route.icon className="h-4 w-4 mr-2 flex-shrink-0" />
              <span className="truncate">{route.label}</span>
            </Button>
          ))}
        </div>
      </aside>
    </>
  )
}
