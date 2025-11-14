"use client"

import { useState } from "react"
import { Header } from "@/components/layout/header"
import { Sidebar } from "@/components/layout/sidebar"
import { UserPlus } from "lucide-react"
import { Button } from "@/components/ui/button"
import { ClientList } from "@/components/agent/client-list"
import { CreateClientDialog } from "@/components/agent/create-client-dialog"
import { RoleGuard } from "@/components/auth/role-guard"


export default function ManageUsersPage() {
  const [showClientDialog, setShowClientDialog] = useState(false)
  const [refreshKey, setRefreshKey] = useState(0)
  const [sidebarOpen, setSidebarOpen] = useState(false)

  return (
    <RoleGuard requiredRole="agent">
      <div className="min-h-screen bg-background">
        <Header onMenuToggle={() => setSidebarOpen(!sidebarOpen)} isMenuOpen={sidebarOpen} />
        <div className="flex">
          <Sidebar isOpen={sidebarOpen} onClose={() => setSidebarOpen(false)} />
          <main className="flex-1 p-3 sm:p-6">
            <div className="mx-auto max-w-7xl">
              {/* Header Section */}
              <div className="mb-8 flex items-start justify-between">
                <div>
                  <h1 className="text-3xl font-bold">Manage Clients</h1>
                  <p className="mt-2 text-muted-foreground">
                    Manage your client profiles and accounts
                  </p>
                </div> 
                <Button className="cursor-pointer" onClick={() => setShowClientDialog(true)}>
                  <UserPlus className="h-4 w-4 mr-2" />
                  Create Client
                </Button>
              </div>

              <ClientList key={refreshKey} />
              </div>
          </main>
        </div>
        <CreateClientDialog
          open={showClientDialog}
          onOpenChange={setShowClientDialog}
          onSuccess={() => {
            setRefreshKey((prev) => prev + 1)
          }}
        />
      </div>
    </RoleGuard>
  )
}
