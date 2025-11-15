"use client"

import { useState } from "react"
import { Header } from "@/components/layout/header"
import { Sidebar } from "@/components/layout/sidebar"
import { Button } from "@/components/ui/button"
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card"
import { Input } from "@/components/ui/input"
import { RoleGuard } from "@/components/auth/role-guard"
import { useAuth } from "@/components/auth/auth-provider"
import { useToast } from "@/hooks/use-toast"
import { useAccountManagement } from "@/hooks/use-account-management"
import { AccountsTable } from "@/components/accounts/accounts-table"
import { CreateAccountDialog } from "@/components/accounts/create-account-dialog"
import { DeleteAccountDialog } from "@/components/accounts/delete-account-dialog"
import { UpdateStatusDialog } from "@/components/accounts/update-status-dialog"
import { getAgentKey } from "@/components/accounts/account-utils"
import { PlusCircle, Search as SearchIcon } from "lucide-react"

interface AccountManagementShellProps {
  requiredRole: "admin" | "agent"
  title: string
  description: string
}

export function AccountManagementShell({ requiredRole, title, description }: AccountManagementShellProps) {
  const { user } = useAuth()
  const { toast } = useToast()
  const agentKey = getAgentKey(user?.username, user?.email, user?.id)
  const [sidebarOpen, setSidebarOpen] = useState(false)

  const {
    loading,
    filteredAccounts,
    clientNameMap,
    clients,
    searchTerm,
    setSearchTerm,
    createState,
    deleteState,
    updateStatusState,
    saving,
    canManage,
  } = useAccountManagement({ agentKey, toast })

  return (
    <RoleGuard requiredRole={requiredRole}>
      <div className="min-h-screen bg-background">
        <Header onMenuToggle={() => setSidebarOpen(!sidebarOpen)} isMenuOpen={sidebarOpen} />
        <div className="flex">
          <Sidebar isOpen={sidebarOpen} onClose={() => setSidebarOpen(false)} />
          <main className="flex-1 p-3 sm:p-6">
            <div className="mx-auto max-w-7xl space-y-6">
              <div className="flex flex-col gap-4 sm:flex-row sm:items-start sm:justify-between">
                <div>
                  <h1 className="text-3xl font-bold">{title}</h1>
                  <p className="text-muted-foreground">{description}</p>
                </div>
                <Button className="cursor-pointer" onClick={createState.openDialog} disabled={!canManage}>
                  <PlusCircle className="mr-2 h-4 w-4" />
                  Create Account
                </Button>
              </div>

              <Card>
                <CardHeader className="space-y-3">
                  <div className="flex flex-col gap-4 md:flex-row md:items-center md:justify-between">
                    <div>
                      <CardTitle>Accounts</CardTitle>
                      <CardDescription>Accounts assigned to you are listed below.</CardDescription>
                    </div>
                    <div className="relative w-full md:w-72">
                      <SearchIcon className="absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-muted-foreground" />
                      <Input
                        placeholder="Search by account, client, or branch"
                        value={searchTerm}
                        onChange={(event) => setSearchTerm(event.target.value)}
                        className="pl-9"
                      />
                    </div>
                  </div>
                  {!loading && (
                    <p className="text-sm text-muted-foreground">
                      Showing {filteredAccounts.length} {filteredAccounts.length === 1 ? "account" : "accounts"}
                    </p>
                  )}
                </CardHeader>
                <CardContent>
                  <AccountsTable
                    accounts={filteredAccounts}
                    loading={loading}
                    clientNameMap={clientNameMap}
                    onRequestDelete={deleteState.requestDelete}
                    onRequestStatusUpdate={updateStatusState.requestStatusUpdate}
                  />
                </CardContent>
              </Card>
            </div>
          </main>
        </div>
      </div>

      <CreateAccountDialog
        open={createState.open}
        clients={clients}
        form={createState.form}
        saving={saving}
        onOpenChange={(open) => {
          if (!open) {
            createState.closeDialog()
          }
        }}
        onFieldChange={createState.setField}
        onSubmit={createState.submit}
      />

      <DeleteAccountDialog
        target={deleteState.target}
        saving={saving}
        onCancel={deleteState.cancel}
        onConfirm={deleteState.confirm}
      />

      <UpdateStatusDialog
        target={updateStatusState.target}
        saving={saving}
        onCancel={updateStatusState.cancel}
        onConfirm={updateStatusState.confirm}
      />
    </RoleGuard>
  )
}
