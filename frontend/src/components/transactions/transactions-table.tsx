import React, { useMemo, useState } from "react"
import { Badge } from "@/components/ui/badge"
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card"
import { Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from "@/components/ui/table"
import type { TransactionModel } from "@/lib/transactions-service"
import { formatDate, getStatusVariant, formatAmount, getAmountClassName } from "@/components/transactions/transaction-utils"
import { Pagination } from "@/components/ui/pagination"

interface TransactionsTableProps {
  transactions: TransactionModel[]
  loading?: boolean
}

const ITEMS_PER_PAGE = 10

export function TransactionsTable({ transactions, loading = false }: TransactionsTableProps) {
  const [currentPage, setCurrentPage] = useState(1)

  // Paginate transactions
  const paginatedTransactions = useMemo(() => {
    const startIndex = (currentPage - 1) * ITEMS_PER_PAGE
    const endIndex = startIndex + ITEMS_PER_PAGE
    return transactions.slice(startIndex, endIndex)
  }, [transactions, currentPage])

  const totalPages = Math.ceil(transactions.length / ITEMS_PER_PAGE)

  // Reset to page 1 when transactions change
  useMemo(() => {
    setCurrentPage(1)
  }, [transactions.length])

  if (loading) {
    return <div className="py-8 text-center text-muted-foreground">Loading transactions...</div>
  }

  if (transactions.length === 0) {
    return (
      <div className="py-8 text-center text-muted-foreground">
        No transactions yet. Start by creating a new transaction for one of your clients.
      </div>
    )
  }

  return (
      <Card>
        <CardHeader>
          <CardTitle>My Clients</CardTitle>
        </CardHeader>
        <CardContent>
        <Table>
          <TableHeader>
            <TableRow>
              <TableHead>Date</TableHead>
              <TableHead>Account ID</TableHead>
              <TableHead>Type</TableHead>
              <TableHead>Receiver/Sender</TableHead>
              <TableHead className="text-right">Amount</TableHead>
              <TableHead>Status</TableHead>
            </TableRow>
          </TableHeader>
          <TableBody>
            {paginatedTransactions.map((transaction) => {
              const statusVariant = getStatusVariant(transaction.transactionStatus)

              return (
                <TableRow key={transaction.id}>
                  <TableCell>{formatDate(transaction.transactionDate)}</TableCell>
                  <TableCell className="font-mono text-sm">{transaction.accountId}</TableCell>
                  <TableCell>
                    <div className="flex items-center gap-2">
                      <span className="capitalize">{transaction.transactionType}</span>
                    </div>
                  </TableCell>
                  <TableCell>{transaction.receiver || "N/A"}</TableCell>
                  <TableCell className={`${getAmountClassName(transaction.transactionType)} text-right`}>
                    {formatAmount(transaction.transactionAmount, transaction.transactionType)}
                  </TableCell>
                  <TableCell>
                    <Badge variant={statusVariant}>
                      {transaction.transactionStatus}
                    </Badge>
                  </TableCell>
                </TableRow>
              )
            })}
          </TableBody>
        </Table>
      </CardContent>

      {totalPages > 1 && (
        <div className="flex items-center justify-between px-6 py-4">
          <p className="text-sm text-muted-foreground">
            Showing {(currentPage - 1) * ITEMS_PER_PAGE + 1} to{" "}
            {Math.min(currentPage * ITEMS_PER_PAGE, transactions.length)} of{" "}
            {transactions.length} transactions
          </p>
          <Pagination
            currentPage={currentPage}
            totalPages={totalPages}
            onPageChange={setCurrentPage}
          />
        </div>
      )}
    </Card>
  )
}