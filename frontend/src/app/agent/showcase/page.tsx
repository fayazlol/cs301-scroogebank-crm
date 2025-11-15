"use client"

import { useState } from "react"
import { Header } from "@/components/layout/header"
import { Sidebar } from "@/components/layout/sidebar"
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card"
import { Button } from "@/components/ui/button"
import { Badge } from "@/components/ui/badge"
import { Download, TrendingUp, TrendingDown, DollarSign, Search, User, Mail, Phone, MapPin } from "lucide-react"
import { Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from "@/components/ui/table"
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from "@/components/ui/select"
import { Input } from "@/components/ui/input"
import { Tabs, TabsContent, TabsList, TabsTrigger } from "@/components/ui/tabs"
import { RoleGuard } from "@/components/auth/role-guard"

const SAMPLE_CLIENT = {
  id: "C001",
  firstName: "Alice",
  lastName: "Johnson",
  dateOfBirth: "1985-03-15",
  gender: "Female",
  email: "alice.johnson@email.com",
  phoneNumber: "+65 9123 4567",
  address: "123 Orchard Road",
  city: "Singapore",
  state: "Central",
  country: "Singapore",
  postalCode: "238858",
  verificationStatus: "Verified" as const,
}

const SAMPLE_ACCOUNT = {
  id: "A001",
  accountType: "Savings Account",
  accountStatus: "Active",
  openingDate: "2023-01-15",
  initialDeposit: 5000,
  currency: "SGD",
  branchId: "BR001",
}

const SAMPLE_TRANSACTIONS = [
  {
    id: "TXN001",
    clientId: "C001",
    accountId: "A001",
    type: "Deposit" as const,
    amount: 5000,
    date: "2023-01-15",
    status: "Completed" as const,
  },
  {
    id: "TXN002",
    clientId: "C001",
    accountId: "A001",
    type: "Deposit" as const,
    amount: 2500,
    date: "2023-02-10",
    status: "Completed" as const,
  },
  {
    id: "TXN003",
    clientId: "C001",
    accountId: "A001",
    type: "Withdrawal" as const,
    amount: 1000,
    date: "2023-02-20",
    status: "Completed" as const,
  },
  {
    id: "TXN004",
    clientId: "C001",
    accountId: "A001",
    type: "Deposit" as const,
    amount: 3000,
    date: "2023-03-05",
    status: "Completed" as const,
  },
  {
    id: "TXN005",
    clientId: "C001",
    accountId: "A001",
    type: "Withdrawal" as const,
    amount: 500,
    date: "2023-03-15",
    status: "Completed" as const,
  },
  {
    id: "TXN006",
    clientId: "C001",
    accountId: "A001",
    type: "Deposit" as const,
    amount: 1500,
    date: "2023-04-01",
    status: "Completed" as const,
  },
  {
    id: "TXN007",
    clientId: "C001",
    accountId: "A001",
    type: "Withdrawal" as const,
    amount: 2000,
    date: "2023-04-10",
    status: "Completed" as const,
  },
  {
    id: "TXN008",
    clientId: "C001",
    accountId: "A001",
    type: "Deposit" as const,
    amount: 4000,
    date: "2023-05-05",
    status: "Completed" as const,
  },
  {
    id: "TXN009",
    clientId: "C001",
    accountId: "A001",
    type: "Deposit" as const,
    amount: 1200,
    date: "2023-05-20",
    status: "Pending" as const,
  },
  {
    id: "TXN010",
    clientId: "C001",
    accountId: "A001",
    type: "Withdrawal" as const,
    amount: 800,
    date: "2023-06-01",
    status: "Completed" as const,
  },
  {
    id: "TXN011",
    clientId: "C001",
    accountId: "A001",
    type: "Deposit" as const,
    amount: 2200,
    date: "2023-06-15",
    status: "Completed" as const,
  },
  {
    id: "TXN012",
    clientId: "C001",
    accountId: "A001",
    type: "Withdrawal" as const,
    amount: 1500,
    date: "2023-06-25",
    status: "Failed" as const,
  },
  {
    id: "TXN013",
    clientId: "C001",
    accountId: "A001",
    type: "Deposit" as const,
    amount: 3500,
    date: "2023-07-10",
    status: "Completed" as const,
  },
]

const SAMPLE_ACTIVITIES = [
  {
    id: "1",
    action: "Create",
    entity: "Client",
    details: "Created client profile for Alice Johnson",
    timestamp: "2023-01-15T10:30:00Z",
  },
  {
    id: "2",
    action: "Create",
    entity: "Account",
    details: "Created Savings Account A001",
    timestamp: "2023-01-15T10:35:00Z",
  },
  {
    id: "3",
    action: "Update",
    entity: "Client",
    details: "Updated phone number",
    timestamp: "2023-02-01T14:20:00Z",
  },
  {
    id: "4",
    action: "Read",
    entity: "Transaction",
    details: "Viewed transaction history",
    timestamp: "2023-03-10T09:15:00Z",
  },
  {
    id: "5",
    action: "Update",
    entity: "Client",
    details: "Verified client identity",
    timestamp: "2023-03-15T11:00:00Z",
  },
]

export default function ShowcasePage() {
  const [filter, setFilter] = useState<string>("all")
  const [searchQuery, setSearchQuery] = useState("")
  const [statusFilter, setStatusFilter] = useState<string>("all")
  const [dateFrom, setDateFrom] = useState("")
  const [dateTo, setDateTo] = useState("")
  const [minAmount, setMinAmount] = useState("")
  const [maxAmount, setMaxAmount] = useState("")
  const [sidebarOpen, setSidebarOpen] = useState(false)

  const filteredTransactions = SAMPLE_TRANSACTIONS.filter((t) => {
    if (filter === "deposit" && t.type !== "Deposit") return false
    if (filter === "withdrawal" && t.type !== "Withdrawal") return false

    if (statusFilter !== "all" && t.status.toLowerCase() !== statusFilter) return false

    if (searchQuery) {
      const query = searchQuery.toLowerCase()
      const matchesId = t.id.toLowerCase().includes(query)
      const matchesAmount = t.amount.toString().includes(query)
      if (!matchesId && !matchesAmount) return false
    }

    if (dateFrom && new Date(t.date) < new Date(dateFrom)) return false
    if (dateTo && new Date(t.date) > new Date(dateTo)) return false

    if (minAmount && t.amount < Number.parseFloat(minAmount)) return false
    if (maxAmount && t.amount > Number.parseFloat(maxAmount)) return false

    return true
  })

  const totalDeposits = SAMPLE_TRANSACTIONS.filter((t) => t.type === "Deposit" && t.status === "Completed").reduce(
    (sum, t) => sum + t.amount,
    0,
  )

  const totalWithdrawals = SAMPLE_TRANSACTIONS.filter(
    (t) => t.type === "Withdrawal" && t.status === "Completed",
  ).reduce((sum, t) => sum + t.amount, 0)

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

  return (
    <RoleGuard requiredRole="agent">
      <div className="min-h-screen bg-background">
        <Header onMenuToggle={() => setSidebarOpen(!sidebarOpen)} isMenuOpen={sidebarOpen} />
        <div className="flex">
          <Sidebar isOpen={sidebarOpen} onClose={() => setSidebarOpen(false)} />
          <main className="flex-1 p-3 sm:p-6">
          <div className="max-w-7xl mx-auto space-y-6">
            {/* Header */}
            <div className="flex items-start justify-between">
              <div>
                <h1 className="text-3xl font-bold">Agent Dashboard - Showcase</h1>
                <p className="text-muted-foreground">Sample client with complete transaction history</p>
              </div>
              <Badge className="bg-blue-500/10 text-blue-700">Demo Mode</Badge>
            </div>

          {/* Tabs for different views */}
          <Tabs defaultValue="transactions" className="space-y-6">
            <TabsList>
              <TabsTrigger value="client">Client Profile</TabsTrigger>
              <TabsTrigger value="transactions">Transactions</TabsTrigger>
              <TabsTrigger value="activity">Activity Log</TabsTrigger>
            </TabsList>

            {/* Client Profile Tab */}
            <TabsContent value="client" className="space-y-6">
              <div className="grid gap-6 md:grid-cols-2">
                <Card>
                  <CardHeader>
                    <CardTitle className="flex items-center gap-2">
                      <User className="h-5 w-5" />
                      Personal Information
                    </CardTitle>
                    <CardDescription>Client's personal details</CardDescription>
                  </CardHeader>
                  <CardContent className="space-y-4">
                    <div className="grid grid-cols-2 gap-4">
                      <div>
                        <p className="text-sm text-muted-foreground">Client ID</p>
                        <p className="font-medium font-mono">{SAMPLE_CLIENT.id}</p>
                      </div>
                      <div>
                        <p className="text-sm text-muted-foreground">Status</p>
                        <Badge className="bg-green-500/10 text-green-700">{SAMPLE_CLIENT.verificationStatus}</Badge>
                      </div>
                    </div>
                    <div className="grid grid-cols-2 gap-4">
                      <div>
                        <p className="text-sm text-muted-foreground">First Name</p>
                        <p className="font-medium">{SAMPLE_CLIENT.firstName}</p>
                      </div>
                      <div>
                        <p className="text-sm text-muted-foreground">Last Name</p>
                        <p className="font-medium">{SAMPLE_CLIENT.lastName}</p>
                      </div>
                    </div>
                    <div className="grid grid-cols-2 gap-4">
                      <div>
                        <p className="text-sm text-muted-foreground">Date of Birth</p>
                        <p className="font-medium">{new Date(SAMPLE_CLIENT.dateOfBirth).toLocaleDateString()}</p>
                      </div>
                      <div>
                        <p className="text-sm text-muted-foreground">Gender</p>
                        <p className="font-medium">{SAMPLE_CLIENT.gender}</p>
                      </div>
                    </div>
                  </CardContent>
                </Card>

                <Card>
                  <CardHeader>
                    <CardTitle className="flex items-center gap-2">
                      <Mail className="h-5 w-5" />
                      Contact Information
                    </CardTitle>
                    <CardDescription>How to reach the client</CardDescription>
                  </CardHeader>
                  <CardContent className="space-y-4">
                    <div className="flex items-start gap-3">
                      <Mail className="h-4 w-4 text-muted-foreground mt-1" />
                      <div>
                        <p className="text-sm text-muted-foreground">Email</p>
                        <p className="font-medium">{SAMPLE_CLIENT.email}</p>
                      </div>
                    </div>
                    <div className="flex items-start gap-3">
                      <Phone className="h-4 w-4 text-muted-foreground mt-1" />
                      <div>
                        <p className="text-sm text-muted-foreground">Phone Number</p>
                        <p className="font-medium">{SAMPLE_CLIENT.phoneNumber}</p>
                      </div>
                    </div>
                    <div className="flex items-start gap-3">
                      <MapPin className="h-4 w-4 text-muted-foreground mt-1" />
                      <div>
                        <p className="text-sm text-muted-foreground">Address</p>
                        <p className="font-medium">
                          {SAMPLE_CLIENT.address}, {SAMPLE_CLIENT.city}
                        </p>
                        <p className="font-medium">
                          {SAMPLE_CLIENT.country} {SAMPLE_CLIENT.postalCode}
                        </p>
                      </div>
                    </div>
                  </CardContent>
                </Card>
              </div>

              <Card>
                <CardHeader>
                  <CardTitle>Account Information</CardTitle>
                  <CardDescription>Client's bank account details</CardDescription>
                </CardHeader>
                <CardContent>
                  <div className="grid gap-4 md:grid-cols-4">
                    <div>
                      <p className="text-sm text-muted-foreground">Account ID</p>
                      <p className="font-medium font-mono">{SAMPLE_ACCOUNT.id}</p>
                    </div>
                    <div>
                      <p className="text-sm text-muted-foreground">Account Type</p>
                      <p className="font-medium">{SAMPLE_ACCOUNT.accountType}</p>
                    </div>
                    <div>
                      <p className="text-sm text-muted-foreground">Status</p>
                      <Badge className="bg-green-500/10 text-green-700">{SAMPLE_ACCOUNT.accountStatus}</Badge>
                    </div>
                    <div>
                      <p className="text-sm text-muted-foreground">Currency</p>
                      <p className="font-medium">{SAMPLE_ACCOUNT.currency}</p>
                    </div>
                  </div>
                </CardContent>
              </Card>
            </TabsContent>

            {/* Transactions Tab */}
            <TabsContent value="transactions" className="space-y-6">
              {/* Summary Cards */}
              <div className="grid gap-4 md:grid-cols-3">
                <Card>
                  <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
                    <CardTitle className="text-sm font-medium">Current Balance</CardTitle>
                    <DollarSign className="h-4 w-4 text-muted-foreground" />
                  </CardHeader>
                  <CardContent>
                    <div className="text-2xl font-bold">
                      {SAMPLE_ACCOUNT.currency} {balance.toLocaleString()}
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
                      {SAMPLE_ACCOUNT.currency} {totalDeposits.toLocaleString()}
                    </div>
                    <p className="text-xs text-muted-foreground">
                      {SAMPLE_TRANSACTIONS.filter((t) => t.type === "Deposit").length} transactions
                    </p>
                  </CardContent>
                </Card>

                <Card>
                  <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
                    <CardTitle className="text-sm font-medium">Total Withdrawals</CardTitle>
                    <TrendingDown className="h-4 w-4 text-red-600" />
                  </CardHeader>
                  <CardContent>
                    <div className="text-2xl font-bold text-red-600">
                      {SAMPLE_ACCOUNT.currency} {totalWithdrawals.toLocaleString()}
                    </div>
                    <p className="text-xs text-muted-foreground">
                      {SAMPLE_TRANSACTIONS.filter((t) => t.type === "Withdrawal").length} transactions
                    </p>
                  </CardContent>
                </Card>
              </div>

              {/* Search & Filter */}
              <Card>
                <CardHeader>
                  <CardTitle>Search & Filter</CardTitle>
                  <CardDescription>Filter transactions by multiple criteria</CardDescription>
                </CardHeader>
                <CardContent className="space-y-4">
                  <div className="grid gap-4 md:grid-cols-2 lg:grid-cols-3">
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

                    <div className="space-y-2">
                      <label className="text-sm font-medium">Date From</label>
                      <Input type="date" value={dateFrom} onChange={(e) => setDateFrom(e.target.value)} />
                    </div>

                    <div className="space-y-2">
                      <label className="text-sm font-medium">Date To</label>
                      <Input type="date" value={dateTo} onChange={(e) => setDateTo(e.target.value)} />
                    </div>

                    <div className="space-y-2">
                      <label className="text-sm font-medium">Min Amount</label>
                      <Input
                        type="number"
                        placeholder="0"
                        value={minAmount}
                        onChange={(e) => setMinAmount(e.target.value)}
                      />
                    </div>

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
                      Showing {filteredTransactions.length} of {SAMPLE_TRANSACTIONS.length} transactions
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
                  <div className="flex items-center justify-between">
                    <div>
                      <CardTitle>Transaction History</CardTitle>
                      <CardDescription>
                        Detailed transaction records for {SAMPLE_CLIENT.firstName} {SAMPLE_CLIENT.lastName}
                      </CardDescription>
                    </div>
                    <Button variant="outline" size="sm">
                      <Download className="h-4 w-4 mr-2" />
                      Export
                    </Button>
                  </div>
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
                                transaction.type === "Deposit"
                                  ? "text-green-600 font-medium"
                                  : "text-red-600 font-medium"
                              }
                            >
                              {transaction.type === "Deposit" ? "+" : "-"}
                              {SAMPLE_ACCOUNT.currency} {transaction.amount.toLocaleString()}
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
            </TabsContent>

            {/* Activity Log Tab */}
            <TabsContent value="activity" className="space-y-6">
              <Card>
                <CardHeader>
                  <CardTitle>Activity Log</CardTitle>
                  <CardDescription>Recent CRUD operations for this client</CardDescription>
                </CardHeader>
                <CardContent>
                  <div className="space-y-4">
                    {SAMPLE_ACTIVITIES.map((activity) => (
                      <div key={activity.id} className="flex items-start gap-4 pb-4 border-b last:border-0">
                        <div className="flex-1">
                          <div className="flex items-center gap-2">
                            <Badge variant="outline">{activity.action}</Badge>
                            <span className="text-sm font-medium">{activity.entity}</span>
                          </div>
                          <p className="text-sm text-muted-foreground mt-1">{activity.details}</p>
                          <p className="text-xs text-muted-foreground mt-1">
                            {new Date(activity.timestamp).toLocaleString()}
                          </p>
                        </div>
                      </div>
                    ))}
                  </div>
                </CardContent>
              </Card>
            </TabsContent>
          </Tabs>
        </div>
      </main>
        </div>
      </div>
    </RoleGuard>
  )
}
