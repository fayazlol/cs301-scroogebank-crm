import React from "react"
import { Badge } from "@/components/ui/badge"
import { Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from "@/components/ui/table"
import type { TransactionModel } from "@/lib/transactions-service"
import { formatDate, getStatusVariant, getTransactionIcon, formatAmount, getAmountClassName } from "@/components/transactions/transaction-utils"

interface TransactionsTableProps {
  transactions: TransactionModel[]
  loading?: boolean
}

export function TransactionsTable({ transactions, loading = false }: TransactionsTableProps) {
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
    <div className="overflow-x-auto">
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
          {transactions.map((transaction) => {
            const statusVariant = getStatusVariant(transaction.transactionStatus)

            return (
              <TableRow key={transaction.id}>
                <TableCell>{formatDate(transaction.transactionDate)}</TableCell>
                <TableCell className="font-mono text-sm">{transaction.id}</TableCell>
                <TableCell>
                  <div className="flex items-center gap-2">
                    {getTransactionIcon(transaction.transactionType)}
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
    </div>
  )
}