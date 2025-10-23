"use client"

import { useState } from "react"
import { Header } from "@/components/layout/header"
import { Sidebar } from "@/components/layout/sidebar"
import { format } from "date-fns"
import { History, Search, Filter, MoreHorizontal, CalendarIcon } from "lucide-react"
import { Button } from "@/components/ui/button"
import { Input } from "@/components/ui/input"
import { Card, CardContent, CardHeader } from "@/components/ui/card"
import { Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from "@/components/ui/table"
import { Badge } from "@/components/ui/badge"
import { DropdownMenu, DropdownMenuContent, DropdownMenuItem, DropdownMenuTrigger } from "@/components/ui/dropdown-menu"
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from "@/components/ui/select"
import { Popover, PopoverContent, PopoverTrigger } from "@/components/ui/popover"
import { Calendar } from "@/components/ui/calendar"
import { RoleGuard } from "@/components/auth/role-guard"

// Placeholder transaction data
const transactions = [
  {
    id: "TXN-001",
    date: new Date(2025, 0, 5),
    clientName: "John Smith",
    agent: "Sarah Johnson",
    type: "Deposit",
    amount: 5000.0,
    status: "Completed",
  },
  {
    id: "TXN-002",
    date: new Date(2025, 0, 6),
    clientName: "Emily Davis",
    agent: "Michael Brown",
    type: "Withdrawal",
    amount: 2500.0,
    status: "Completed",
  },
  {
    id: "TXN-003",
    date: new Date(2025, 0, 7),
    clientName: "Robert Wilson",
    agent: "Sarah Johnson",
    type: "Transfer",
    amount: 10000.0,
    status: "Pending",
  },
  {
    id: "TXN-004",
    date: new Date(2025, 0, 7),
    clientName: "Maria Garcia",
    agent: "David Lee",
    type: "Deposit",
    amount: 7500.0,
    status: "Failed",
  },
  {
    id: "TXN-005",
    date: new Date(2025, 0, 8),
    clientName: "James Anderson",
    agent: "Michael Brown",
    type: "Withdrawal",
    amount: 3200.0,
    status: "Completed",
  },
  {
    id: "TXN-006",
    date: new Date(2025, 0, 8),
    clientName: "Lisa Martinez",
    agent: "Sarah Johnson",
    type: "Transfer",
    amount: 15000.0,
    status: "Pending",
  },
  {
    id: "TXN-007",
    date: new Date(2025, 0, 9),
    clientName: "William Taylor",
    agent: "David Lee",
    type: "Deposit",
    amount: 4800.0,
    status: "Completed",
  },
  {
    id: "TXN-008",
    date: new Date(2025, 0, 9),
    clientName: "Jennifer Thomas",
    agent: "Michael Brown",
    type: "Withdrawal",
    amount: 1200.0,
    status: "Failed",
  },
]

// Function to get status badge styling
function getStatusBadgeClass(status: string) {
  switch (status) {
    case "Completed":
      return "bg-green-100 text-green-700 hover:bg-green-100"
    case "Pending":
      return "bg-yellow-100 text-yellow-700 hover:bg-yellow-100"
    case "Failed":
      return "bg-red-100 text-red-700 hover:bg-red-100"
    default:
      return "bg-gray-100 text-gray-700 hover:bg-gray-100"
  }
}

export default function AdminTransactionsPage() {
  const [searchQuery, setSearchQuery] = useState("")
  const [selectedDate, setSelectedDate] = useState<Date | undefined>(undefined)
  const [typeFilter, setTypeFilter] = useState("all")
  const [statusFilter, setStatusFilter] = useState("all")

  // Format currency
  const formatCurrency = (amount: number) => {
    return new Intl.NumberFormat("en-US", {
      style: "currency",
      currency: "USD",
    }).format(amount)
  }

  return (
    <RoleGuard requiredRole="admin">
      <div className="min-h-screen bg-background">
          <Header />
          <div className="flex">
              <Sidebar />
              <main className="flex-1 p-6">
                  <div className="mx-auto max-w-7xl space-y-6">
                      {/* Header */}
                      <div className="space-y-2">
                      <div className="flex items-center gap-2">
                          <h1 className="text-3xl font-bold">System-Wide Transaction Monitor</h1>
                      </div>
                      <p className="text-muted-foreground">
                          View and audit all client transactions processed across the bank system
                      </p>
                      </div>

                      {/* Filters Card */}
                      <Card>
                      <CardHeader>
                          <div className="space-y-4">
                          {/* Search Input */}
                          <div className="relative">
                              <Search className="absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-muted-foreground" />
                              <Input
                              placeholder="Search by client or transaction ID..."
                              value={searchQuery}
                              onChange={(e) => setSearchQuery(e.target.value)}
                              className="pl-9"
                              />
                          </div>

                          {/* Filter Controls */}
                          <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
                              {/* Date Filter */}
                              <Popover>
                              <PopoverTrigger asChild>
                                  <Button variant="outline" className="justify-start text-left font-normal bg-transparent">
                                  <CalendarIcon className="mr-2 h-4 w-4" />
                                  {selectedDate ? format(selectedDate, "PPP") : "Filter by Date"}
                                  </Button>
                              </PopoverTrigger>
                              <PopoverContent className="w-auto p-0" align="start">
                                  <Calendar mode="single" selected={selectedDate} onSelect={setSelectedDate} initialFocus />
                                  {selectedDate && (
                                  <div className="border-t p-3">
                                      <Button
                                      variant="outline"
                                      className="w-full bg-transparent"
                                      onClick={() => setSelectedDate(undefined)}
                                      >
                                      Clear Date
                                      </Button>
                                  </div>
                                  )}
                              </PopoverContent>
                              </Popover>

                              {/* Type Filter */}
                              <Select value={typeFilter} onValueChange={setTypeFilter}>
                              <SelectTrigger>
                                  <SelectValue placeholder="All Types" />
                              </SelectTrigger>
                              <SelectContent>
                                  <SelectItem value="all">All Types</SelectItem>
                                  <SelectItem value="deposit">Deposit</SelectItem>
                                  <SelectItem value="withdrawal">Withdrawal</SelectItem>
                                  <SelectItem value="transfer">Transfer</SelectItem>
                              </SelectContent>
                              </Select>

                              {/* Status Filter */}
                              <Select value={statusFilter} onValueChange={setStatusFilter}>
                              <SelectTrigger>
                                  <SelectValue placeholder="All Statuses" />
                              </SelectTrigger>
                              <SelectContent>
                                  <SelectItem value="all">All Statuses</SelectItem>
                                  <SelectItem value="completed">Completed</SelectItem>
                                  <SelectItem value="pending">Pending</SelectItem>
                                  <SelectItem value="failed">Failed</SelectItem>
                              </SelectContent>
                              </Select>

                              {/* Apply Filters Button */}
                              <Button className="w-full">
                              <Filter className="mr-2 h-4 w-4" />
                              Apply Filters
                              </Button>
                          </div>
                          </div>
                      </CardHeader>
                      </Card>

                      {/* Transactions Table */}
                      <Card>
                      <CardContent className="p-0">
                          <Table>
                          <TableHeader>
                              <TableRow>
                              <TableHead>ID</TableHead>
                              <TableHead>Date</TableHead>
                              <TableHead>Client Name</TableHead>
                              <TableHead>Agent</TableHead>
                              <TableHead>Type</TableHead>
                              <TableHead className="text-right">Amount</TableHead>
                              <TableHead>Status</TableHead>
                              <TableHead className="w-[50px]">Actions</TableHead>
                              </TableRow>
                          </TableHeader>
                          <TableBody>
                              {transactions.map((transaction) => (
                              <TableRow key={transaction.id}>
                                  <TableCell className="font-medium">{transaction.id}</TableCell>
                                  <TableCell>{format(transaction.date, "MMM dd, yyyy")}</TableCell>
                                  <TableCell>{transaction.clientName}</TableCell>
                                  <TableCell>{transaction.agent}</TableCell>
                                  <TableCell>{transaction.type}</TableCell>
                                  <TableCell className="text-right font-medium">{formatCurrency(transaction.amount)}</TableCell>
                                  <TableCell>
                                  <Badge className={getStatusBadgeClass(transaction.status)}>{transaction.status}</Badge>
                                  </TableCell>
                                  <TableCell>
                                  <DropdownMenu>
                                      <DropdownMenuTrigger asChild>
                                      <Button variant="ghost" size="icon">
                                          <MoreHorizontal className="h-4 w-4" />
                                          <span className="sr-only">Open menu</span>
                                      </Button>
                                      </DropdownMenuTrigger>
                                      <DropdownMenuContent align="end">
                                      <DropdownMenuItem>View Details</DropdownMenuItem>
                                      <DropdownMenuItem>Audit Trail</DropdownMenuItem>
                                      </DropdownMenuContent>
                                  </DropdownMenu>
                                  </TableCell>
                              </TableRow>
                              ))}
                          </TableBody>
                          </Table>
                      </CardContent>
                      </Card>
                  </div>
              </main>
          </div>
      </div>
    </RoleGuard>
  )
}
