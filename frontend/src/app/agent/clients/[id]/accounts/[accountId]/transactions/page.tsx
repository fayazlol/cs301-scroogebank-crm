"use client"

import { use, useEffect, useState } from "react"
import { Header } from "@/components/layout/header"
import { Sidebar } from "@/components/layout/sidebar"
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card"
import { Button } from "@/components/ui/button"
import { Badge } from "@/components/ui/badge"
import { ArrowLeft, Download, TrendingUp, TrendingDown, DollarSign, Search } from "lucide-react"
import { useRouter } from "next/navigation"
import { Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from "@/components/ui/table"
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from "@/components/ui/select"
import { Input } from "@/components/ui/input"
import { RoleGuard } from "@/components/auth/role-guard"

interface Transaction {
  id: string
  clientId: string
  accountId: string
  type: "Deposit" | "Withdrawal"
  amount: number
  date: string
  status: "Completed" | "Pending" | "Failed"
}

interface Account {
  id: string
  accountType: string
  currency: string
}

export default function TransactionsPage({
  params,
}: {
  params: Promise<{ clientId: string; accountId: string }>
}) {
  const { clientId, accountId } = use(params)
  const router = useRouter()
  const [transactions, setTransactions] = useState<Transaction[]>([])
  const [account, setAccount] = useState<Account | null>(null)
  const [loading, setLoading] = useState(true)
  const [filter, setFilter] = useState<string>("all")
  const [searchQuery, setSearchQuery] = useState("")
  const [statusFilter, setStatusFilter] = useState<string>("all")
  const [dateFrom, setDateFrom] = useState("")
  const [dateTo, setDateTo] = useState("")
  const [minAmount, setMinAmount] = useState("")
  const [maxAmount, setMaxAmount] = useState("")

  useEffect(() => {
    fetchData()
  }, [accountId])

  const fetchData = async () => {
    try {
      const [transactionsRes, accountRes] = await Promise.all([
        fetch(`/api/transactions?accountId=${accountId}`),
        fetch(`/api/accounts/${accountId}`),
      ])

      const transactionsData = await transactionsRes.json()
      const accountData = await accountRes.json()

      setTransactions(transactionsData)
      setAccount(accountData)
    } catch (error) {
      console.error("Failed to fetch data:", error)
    } finally {
      setLoading(false)
    }
  }

  const filteredTransactions = transactions.filter((t) => {
    // Type filter
    if (filter === "deposit" && t.type !== "Deposit") return false
    if (filter === "withdrawal" && t.type !== "Withdrawal") return false

    // Status filter
    if (statusFilter !== "all" && t.status.toLowerCase() !== statusFilter) return false

    // Search filter (transaction ID or amount)
    if (searchQuery) {
      const query = searchQuery.toLowerCase()
      const matchesId = t.id.toLowerCase().includes(query)
      const matchesAmount = t.amount.toString().includes(query)
      if (!matchesId && !matchesAmount) return false
    }

    // Date range filter
    if (dateFrom && new Date(t.date) < new Date(dateFrom)) return false
    if (dateTo && new Date(t.date) > new Date(dateTo)) return false

    // Amount range filter
    if (minAmount && t.amount < Number.parseFloat(minAmount)) return false
    if (maxAmount && t.amount > Number.parseFloat(maxAmount)) return false

    return true
  })

  const totalDeposits = transactions
    .filter((t) => t.type === "Deposit" && t.status === "Completed")
    .reduce((sum, t) => sum + t.amount, 0)

  const totalWithdrawals = transactions
    .filter((t) => t.type === "Withdrawal" && t.status === "Completed")
    .reduce((sum, t) => sum + t.amount, 0)

  const balance = totalDeposits - totalWithdrawals

  const clearFilters = () => {
    setSearchQuery("")
    setFilter("all")
    setStatusFilter("all")
    setDateFrom("")
    setDateTo("")
    setMinAmount("")
    setMaxAmount("")
  }

  const getStatusColor = (status: string) => {
    switch (status) {
      case "Completed":
        return "bg-green-500/10 text-green-700 dark:text-green-400"
      case "Pending":
        return "bg-yellow-500/10 text-yellow-700 dark:text-yellow-400"
      case "Failed":
        return "bg-red-500/10 text-red-700 dark:text-red-400"
      default:
        return "bg-gray-500/10 text-gray-700 dark:text-gray-400"
    }
  }

  if (loading) {
    return (
      <div className="min-h-screen bg-background">
        <Header />
        <main className="p-6">
          <div className="text-center text-muted-foreground">Loading transactions...</div>
        </main>
      </div>
    )
  }

  return (
    <RoleGuard requiredRole="agent">
      <div className="min-h-screen bg-background">
        <Header />
        <div className="flex">
          <Sidebar />
            <main className="flex-1 p-6">
              <div className="max-w-7xl mx-auto space-y-6">
                <div className="flex items-center gap-4">
                  <Button variant="ghost" size="sm" className="cursor-pointer" onClick={() => router.push(`/agent/clients/${clientId}`)}>
                    <ArrowLeft className="h-4 w-4 mr-2" />
                    Back to Client
                  </Button>
                </div>

                <div className="flex items-start justify-between">
                  <div>
                  <h1 className="text-3xl font-bold">Account Transactions</h1>
                  <p className="text-muted-foreground">
                    Account ID: {accountId} • {account?.accountType}
                  </p>
                </div>
                <Button variant="outline" className="cursor-pointer">
                  <Download className="h-4 w-4 mr-2" />
                  Export
                </Button>
              </div>

              {/* Summary Cards */}
              <div className="grid gap-4 md:grid-cols-3">
                <Card>
                  <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
                    <CardTitle className="text-sm font-medium">Current Balance</CardTitle>
                    <DollarSign className="h-4 w-4 text-muted-foreground" />
                  </CardHeader>
                  <CardContent>
                    <div className="text-2xl font-bold">
                      {account?.currency} {balance.toLocaleString()}
                    </div>
                    <p className="text-xs text-muted-foreground">Total deposits - withdrawals</p>
                  </CardContent>
                </Card>

                <Card>
                  <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
                    <CardTitle className="text-sm font-medium">Total Deposits</CardTitle>
                    <TrendingUp className="h-4 w-4 text-green-600" />
                  </CardHeader>
                  <CardContent>
                    <div className="text-2xl font-bold text-green-600">
                      {account?.currency} {totalDeposits.toLocaleString()}
                    </div>
                    <p className="text-xs text-muted-foreground">All completed deposits</p>
                  </CardContent>
                </Card>

                <Card>
                  <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
                    <CardTitle className="text-sm font-medium">Total Withdrawals</CardTitle>
                    <TrendingDown className="h-4 w-4 text-red-600" />
                  </CardHeader>
                  <CardContent>
                    <div className="text-2xl font-bold text-red-600">
                      {account?.currency} {totalWithdrawals.toLocaleString()}
                    </div>
                    <p className="text-xs text-muted-foreground">All completed withdrawals</p>
                  </CardContent>
                </Card>
              </div>

              <Card>
                <CardHeader>
                  <CardTitle>Search & Filter</CardTitle>
                  <CardDescription>Filter transactions by multiple criteria</CardDescription>
                </CardHeader>
                <CardContent className="space-y-4">
                  <div className="grid gap-4 md:grid-cols-2 lg:grid-cols-3">
                    {/* Search */}
                    <div className="space-y-2">
                      <label className="text-sm font-medium">Search</label>
                      <div className="relative">
                        <Search className="absolute left-3 top-1/2 -translate-y-1/2 h-4 w-4 text-muted-foreground" />
                        <Input
                          placeholder="Transaction ID or Amount"
                          value={searchQuery}
                          onChange={(e) => setSearchQuery(e.target.value)}
                          className="pl-9"
                        />
                      </div>
                    </div>

                    {/* Transaction Type */}
                    <div className="space-y-2">
                      <label className="text-sm font-medium">Transaction Type</label>
                      <Select value={filter} onValueChange={setFilter}>
                        <SelectTrigger>
                          <SelectValue />
                        </SelectTrigger>
                        <SelectContent>
                          <SelectItem value="all">All Types</SelectItem>
                          <SelectItem value="deposit">Deposits Only</SelectItem>
                          <SelectItem value="withdrawal">Withdrawals Only</SelectItem>
                        </SelectContent>
                      </Select>
                    </div>

                    {/* Status */}
                    <div className="space-y-2">
                      <label className="text-sm font-medium">Status</label>
                      <Select value={statusFilter} onValueChange={setStatusFilter}>
                        <SelectTrigger>
                          <SelectValue />
                        </SelectTrigger>
                        <SelectContent>
                          <SelectItem value="all">All Statuses</SelectItem>
                          <SelectItem value="completed">Completed</SelectItem>
                          <SelectItem value="pending">Pending</SelectItem>
                          <SelectItem value="failed">Failed</SelectItem>
                        </SelectContent>
                      </Select>
                    </div>

                    {/* Date From */}
                    <div className="space-y-2">
                      <label className="text-sm font-medium">Date From</label>
                      <Input type="date" value={dateFrom} onChange={(e) => setDateFrom(e.target.value)} />
                    </div>

                    {/* Date To */}
                    <div className="space-y-2">
                      <label className="text-sm font-medium">Date To</label>
                      <Input type="date" value={dateTo} onChange={(e) => setDateTo(e.target.value)} />
                    </div>

                    {/* Min Amount */}
                    <div className="space-y-2">
                      <label className="text-sm font-medium">Min Amount</label>
                      <Input
                        type="number"
                        placeholder="0"
                        value={minAmount}
                        onChange={(e) => setMinAmount(e.target.value)}
                      />
                    </div>

                    {/* Max Amount */}
                    <div className="space-y-2">
                      <label className="text-sm font-medium">Max Amount</label>
                      <Input
                        type="number"
                        placeholder="No limit"
                        value={maxAmount}
                        onChange={(e) => setMaxAmount(e.target.value)}
                      />
                    </div>
                  </div>

                  <div className="flex items-center justify-between pt-2">
                    <p className="text-sm text-muted-foreground">
                      Showing {filteredTransactions.length} of {transactions.length} transactions
                    </p>
                    <Button variant="outline" size="sm" onClick={clearFilters}>
                      Clear Filters
                    </Button>
                  </div>
                </CardContent>
              </Card>

              {/* Transactions Table */}
              <Card>
                <CardHeader>
                  <CardTitle>Transaction History</CardTitle>
                  <CardDescription>Detailed transaction records</CardDescription>
                </CardHeader>
                <CardContent>
                  {filteredTransactions.length === 0 ? (
                    <div className="text-center text-muted-foreground py-8">
                      No transactions found matching your filters
                    </div>
                  ) : (
                    <Table>
                      <TableHeader>
                        <TableRow>
                          <TableHead>Transaction ID</TableHead>
                          <TableHead>Type</TableHead>
                          <TableHead>Amount</TableHead>
                          <TableHead>Date</TableHead>
                          <TableHead>Status</TableHead>
                        </TableRow>
                      </TableHeader>
                      <TableBody>
                        {filteredTransactions.map((transaction) => (
                          <TableRow key={transaction.id}>
                            <TableCell className="font-mono text-sm">{transaction.id}</TableCell>
                            <TableCell>
                              <div className="flex items-center gap-2">
                                {transaction.type === "Deposit" ? (
                                  <TrendingUp className="h-4 w-4 text-green-600" />
                                ) : (
                                  <TrendingDown className="h-4 w-4 text-red-600" />
                                )}
                                <span>{transaction.type}</span>
                              </div>
                            </TableCell>
                            <TableCell
                              className={
                                transaction.type === "Deposit" ? "text-green-600 font-medium" : "text-red-600 font-medium"
                              }
                            >
                              {transaction.type === "Deposit" ? "+" : "-"}
                              {account?.currency} {transaction.amount.toLocaleString()}
                            </TableCell>
                            <TableCell>{new Date(transaction.date).toLocaleDateString()}</TableCell>
                            <TableCell>
                              <Badge className={getStatusColor(transaction.status)}>{transaction.status}</Badge>
                            </TableCell>
                          </TableRow>
                        ))}
                      </TableBody>
                    </Table>
                  )}
                </CardContent>
              </Card>
            </div>
          </main>
      </div>
    </div>
    </RoleGuard>
  )
}
