"use client"

import { useAuth } from "@/components/auth/auth-provider"
import { RoleGuard } from "@/components/auth/role-guard"
import { Header } from "@/components/layout/header"
import { Sidebar } from "@/components/layout/sidebar"
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card"
import { Input } from "@/components/ui/input"
import { useToast } from "@/hooks/use-toast"
import { useTransactionManagement } from "@/hooks/use-transaction-management"
import { TransactionsTable } from "@/components/transactions/transactions-table"
import { Search as SearchIcon } from "lucide-react"


interface TransactionManagementShellProps {
  requiredRole: "agent" | "admin"
  title: string
  description: string
}

export function TransactionManagementShell({
  requiredRole,
  title,
  description,
}: TransactionManagementShellProps) {
  const { user } = useAuth()
  const { toast } = useToast()

  const {
    loading,
    filteredTransactions,
    transactions,
    searchTerm,
    setSearchTerm,
    typeFilter,
    setTypeFilter,
    statusFilter,
    setStatusFilter,
    dateFrom,
    setDateFrom,
    dateTo,
    setDateTo,
    minAmount,
    setMinAmount,
    maxAmount,
    setMaxAmount,
    clearFilters,
    refresh,
  } = useTransactionManagement({
    agentKey: user?.id,
    toast,
  })

  return (
    <RoleGuard requiredRole={requiredRole}>
      <div className="min-h-screen bg-background">
        <Header />
        <div className="flex">
          <Sidebar />
          <main className="flex-1 p-6">
            <div className="mx-auto max-w-7xl space-y-6">
              {/* Header */}
              <div className="space-y-2">
                <h1 className="text-3xl font-bold">{title}</h1>
                <p className="text-muted-foreground">{description}</p>
              </div>

              {/* Transactions Table */}
              <Card>
                <CardHeader className="space-y-3">
                  <div className="flex flex-col gap-4 md:flex-row md:items-center md:justify-between">
                    <div>
                      <CardTitle>Transactions</CardTitle>
                      <CardDescription>Transactions of your clients are listed below.</CardDescription>
                    </div>
                    <div className="relative w-full md:w-72">
                      <SearchIcon className="absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-muted-foreground" />
                      <Input
                        placeholder="Search by account ID"
                        value={searchTerm}
                        onChange={(event) => setSearchTerm(event.target.value)}
                        className="pl-9"
                      />
                    </div>
                  </div>
                  {!loading && (
                    <p className="text-sm text-muted-foreground">
                      Showing {filteredTransactions.length} {filteredTransactions.length === 1 ? "transaction" : "transactions"}
                    </p>
                  )}
                </CardHeader>
                <CardContent className="p-0">
                  <TransactionsTable transactions={filteredTransactions} loading={loading} />
                </CardContent>
              </Card>
            </div>
          </main>
        </div>
      </div>
    </RoleGuard>
  )
}