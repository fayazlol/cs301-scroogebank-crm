import React, { useMemo, useState } from "react"
import { Button } from "@/components/ui/button"
import { Badge } from "@/components/ui/badge"
import { Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from "@/components/ui/table"
import { formatCurrency, formatDate, getStatusVariant } from "@/components/accounts/account-utils"
import { getClientDisplayName, type Account } from "@/lib/mock-data/accounts"
import { Trash2, Edit } from "lucide-react"
import { Pagination } from "@/components/ui/pagination"

interface AccountsTableProps {
  accounts: Account[]
  loading: boolean
  clientNameMap: Map<string, string>
  onRequestDelete: (account: Account) => void
  onRequestStatusUpdate?: (account: Account) => void
}

const ITEMS_PER_PAGE = 10

export function AccountsTable({ accounts, loading, clientNameMap, onRequestDelete, onRequestStatusUpdate }: AccountsTableProps) {
  const [currentPage, setCurrentPage] = useState(1)

  // Paginate accounts
  const paginatedAccounts = useMemo(() => {
    const startIndex = (currentPage - 1) * ITEMS_PER_PAGE
    const endIndex = startIndex + ITEMS_PER_PAGE
    return accounts.slice(startIndex, endIndex)
  }, [accounts, currentPage])

  const totalPages = Math.ceil(accounts.length / ITEMS_PER_PAGE)

  // Reset to page 1 when accounts change
  useMemo(() => {
    setCurrentPage(1)
  }, [accounts.length])

  if (loading) {
    return <div className="py-8 text-center text-muted-foreground">Loading accounts...</div>
  }

  if (accounts.length === 0) {
    return (
      <div className="py-8 text-center text-muted-foreground">
        No accounts yet. Start by creating a new account for one of your clients.
      </div>
    )
  }

  return (
    <div className="overflow-x-auto">
      <Table>
        <TableHeader>
          <TableRow>
            <TableHead>Account ID</TableHead>
            <TableHead>Client</TableHead>
            <TableHead>Type</TableHead>
            <TableHead>Status</TableHead>
            <TableHead>Opening Date</TableHead>
            <TableHead>Initial Deposit</TableHead>
            <TableHead>Branch</TableHead>
            <TableHead className="text-right">Actions</TableHead>
          </TableRow>
        </TableHeader>
        <TableBody>
          {paginatedAccounts.map((account) => {
            const clientName = clientNameMap.get(account.clientId) || getClientDisplayName(account.clientId)
            const statusLabel = account.accountStatus ?? "Pending"
            const statusVariant = getStatusVariant(account.accountStatus)

            return (
              <TableRow key={account.accountId}>
                <TableCell className="font-mono text-sm">{account.accountId}</TableCell>
                <TableCell className="font-medium">{clientName}</TableCell>
                <TableCell>{account.accountType}</TableCell>
                <TableCell>
                  <Badge variant={statusVariant}>{statusLabel}</Badge>
                </TableCell>
                <TableCell>{formatDate(account.openingDate)}</TableCell>
                <TableCell>{formatCurrency(account.initialDeposit, account.currency)}</TableCell>
                <TableCell>{account.branchId}</TableCell>
                <TableCell className="text-right">
                  <div className="flex justify-end gap-2">
                    {onRequestStatusUpdate && account.accountStatus === "Pending" && (
                      <Button
                        variant="ghost"
                        size="sm"
                        className="cursor-pointer text-blue-600 hover:text-blue-700 dark:text-blue-400 dark:hover:text-blue-300"
                        onClick={() => onRequestStatusUpdate(account)}
                        title="Update status to Active"
                      >
                        <Edit className="h-4 w-4" />
                        <span className="sr-only">Update status</span>
                      </Button>
                    )}
                    <Button
                      variant="ghost"
                      size="sm"
                      className="cursor-pointer text-destructive hover:text-destructive"
                      onClick={() => onRequestDelete(account)}
                    >
                      <Trash2 className="h-4 w-4" />
                      <span className="sr-only">Delete account</span>
                    </Button>
                  </div>
                </TableCell>
              </TableRow>
            )
          })}
        </TableBody>
      </Table>

      {totalPages > 1 && (
        <div className="flex items-center justify-between pt-4 mt-4 border-t">
          <p className="text-sm text-muted-foreground">
            Showing {(currentPage - 1) * ITEMS_PER_PAGE + 1} to{" "}
            {Math.min(currentPage * ITEMS_PER_PAGE, accounts.length)} of{" "}
            {accounts.length} accounts
          </p>
          <Pagination
            currentPage={currentPage}
            totalPages={totalPages}
            onPageChange={setCurrentPage}
          />
        </div>
      )}
    </div>
  )
}
