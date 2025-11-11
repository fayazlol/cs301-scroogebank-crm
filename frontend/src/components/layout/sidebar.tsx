"use client"

import { usePathname, useRouter } from "next/navigation"
import { cn } from "@/lib/utils"
import { Button } from "@/components/ui/button"
import { LayoutDashboard, Users, ArrowRightLeft, CreditCard, ListChecks } from "lucide-react"
import { useAuth } from "@/components/auth/auth-provider"

export function Sidebar() {
  const pathname = usePathname()
  const router = useRouter()
  const { user } = useAuth()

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
    {
      label: "View Transactions",
      icon: ArrowRightLeft,
      href: "/admin/transactions",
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
    <div className="w-64 border-r bg-card h-[calc(100vh-4rem)]">
      <div className="p-4 space-y-2">
        {routes.map((route) => (
          <Button
            key={route.href}
            variant={pathname === route.href ? "secondary" : "ghost"}
            className={cn("w-full justify-start cursor-pointer", pathname === route.href && "bg-secondary")}
            onClick={() => router.push(route.href)}
          >
            <route.icon className="h-4 w-4 mr-2" />
            {route.label}
          </Button>
        ))}
      </div>
    </div>
  )
}
