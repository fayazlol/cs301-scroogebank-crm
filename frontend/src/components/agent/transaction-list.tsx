"use client"

import { Badge } from "@/components/ui/badge"
import { Button } from "@/components/ui/button"
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card"
import { Input } from "@/components/ui/input"
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from "@/components/ui/select"
import { Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from "@/components/ui/table"
import { useToast } from "@/hooks/use-toast"
import { ArrowDownLeft, ArrowUpRight, Search } from "lucide-react"
import { useEffect, useState } from "react"

interface Transaction {
    id: string
    accountId: string
    transactionType: string
    amount: number
    currency: string
    transactionDate: string
    description: string
    status: string
    balanceAfter?: number
}

// Dummy transaction data for testing
const DUMMY_TRANSACTIONS: Transaction[] = [
    {
        id: "T001",
        accountId: "A001",
        transactionType: "Deposit",
        amount: 5000,
        currency: "SGD",
        transactionDate: "2024-01-15T10:00:00",
        description: "Initial deposit",
        status: "Completed",
        balanceAfter: 5000,
    },
    {
        id: "T002",
        accountId: "A001",
        transactionType: "Deposit",
        amount: 2500,
        currency: "SGD",
        transactionDate: "2024-02-01T14:30:00",
        description: "Salary deposit",
        status: "Completed",
        balanceAfter: 7500,
    },
    {
        id: "T003",
        accountId: "A001",
        transactionType: "Withdrawal",
        amount: 1000,
        currency: "SGD",
        transactionDate: "2024-02-15T09:15:00",
        description: "ATM withdrawal",
        status: "Completed",
        balanceAfter: 6500,
    },
    {
        id: "T004",
        accountId: "A001",
        transactionType: "Deposit",
        amount: 6000,
        currency: "SGD",
        transactionDate: "2024-03-01T11:00:00",
        description: "Salary deposit",
        status: "Completed",
        balanceAfter: 12500,
    },
    {
        id: "T005",
        accountId: "A002",
        transactionType: "Deposit",
        amount: 10000,
        currency: "SGD",
        transactionDate: "2024-02-20T10:00:00",
        description: "Initial deposit",
        status: "Completed",
        balanceAfter: 10000,
    },
    {
        id: "T006",
        accountId: "A002",
        transactionType: "Withdrawal",
        amount: 1250,
        currency: "SGD",
        transactionDate: "2024-03-05T16:20:00",
        description: "Bill payment",
        status: "Completed",
        balanceAfter: 8750,
    },
    {
        id: "T007",
        accountId: "A003",
        transactionType: "Deposit",
        amount: 3000,
        currency: "SGD",
        transactionDate: "2024-03-10T10:00:00",
        description: "Initial deposit",
        status: "Completed",
        balanceAfter: 3000,
    },
    {
        id: "T008",
        accountId: "A003",
        transactionType: "Deposit",
        amount: 250,
        currency: "SGD",
        transactionDate: "2024-03-20T12:30:00",
        description: "Interest credit",
        status: "Completed",
        balanceAfter: 3250,
    },
]

export function TransactionList({ accountId }: { accountId: string }) {
    const [transactions, setTransactions] = useState<Transaction[]>([])
    const [filteredTransactions, setFilteredTransactions] = useState<Transaction[]>([])
    const [loading, setLoading] = useState(true)
    const [searchTerm, setSearchTerm] = useState("")
    const [typeFilter, setTypeFilter] = useState<string>("all")
    const [statusFilter, setStatusFilter] = useState<string>("all")
    const [dateFrom, setDateFrom] = useState("")
    const [dateTo, setDateTo] = useState("")
    const [minAmount, setMinAmount] = useState("")
    const [maxAmount, setMaxAmount] = useState("")
    const { toast } = useToast()

    useEffect(() => {
        fetchTransactions()
    }, [accountId])

    useEffect(() => {
        filterTransactions()
    }, [transactions, searchTerm, typeFilter, statusFilter, dateFrom, dateTo, minAmount, maxAmount])

    const fetchTransactions = async () => {
        try {
            setLoading(true)

            // Use dummy data for now (remove this when API is ready)
            const accountTransactions = DUMMY_TRANSACTIONS.filter(t => t.accountId === accountId)

            // Simulate delay
            await new Promise(resolve => setTimeout(resolve, 300))

            setTransactions(accountTransactions)

            // Uncomment this when API is ready:
            // const transactionServiceUrl = process.env.NEXT_PUBLIC_TRANSACTION_SERVICE_URL
            // const response = await fetch(`${transactionServiceUrl}/transactions?accountId=${accountId}`, {
            //   credentials: 'include',
            // })
            // if (!response.ok) {
            //   throw new Error("Failed to fetch transactions")
            // }
            // const data = await response.json()
            // setTransactions(Array.isArray(data) ? data : [])
        } catch (error) {
            console.error("Failed to fetch transactions:", error)
            toast({
                title: "Error",
                description: "Failed to load transactions. Please try again.",
                variant: "destructive",
            })
            setTransactions([])
        } finally {
            setLoading(false)
        }
    }

    const filterTransactions = () => {
        let filtered = [...transactions]

        // Search filter (ID, description, or amount)
        if (searchTerm) {
            filtered = filtered.filter(transaction => {
                const query = searchTerm.toLowerCase()
                const matchesId = transaction.id.toLowerCase().includes(query)
                const matchesDescription = transaction.description.toLowerCase().includes(query)
                const matchesAmount = transaction.amount.toString().includes(query)
                return matchesId || matchesDescription || matchesAmount
            })
        }

        // Type filter
        if (typeFilter !== "all") {
            filtered = filtered.filter(transaction =>
                transaction.transactionType.toLowerCase() === typeFilter.toLowerCase()
            )
        }

        // Status filter
        if (statusFilter !== "all") {
            filtered = filtered.filter(transaction =>
                transaction.status.toLowerCase() === statusFilter.toLowerCase()
            )
        }

        // Date range filter
        if (dateFrom) {
            filtered = filtered.filter(transaction =>
                new Date(transaction.transactionDate) >= new Date(dateFrom)
            )
        }

        if (dateTo) {
            filtered = filtered.filter(transaction =>
                new Date(transaction.transactionDate) <= new Date(dateTo)
            )
        }

        // Amount range filter
        if (minAmount) {
            filtered = filtered.filter(transaction =>
                transaction.amount >= Number.parseFloat(minAmount)
            )
        }

        if (maxAmount) {
            filtered = filtered.filter(transaction =>
                transaction.amount <= Number.parseFloat(maxAmount)
            )
        }

        setFilteredTransactions(filtered)
    }

    const clearFilters = () => {
        setSearchTerm("")
        setTypeFilter("all")
        setStatusFilter("all")
        setDateFrom("")
        setDateTo("")
        setMinAmount("")
        setMaxAmount("")
    }

    const getStatusVariant = (status: string) => {
        switch (status) {
            case "Completed":
                return "default"
            case "Pending":
                return "secondary"
            case "Failed":
                return "destructive"
            default:
                return "secondary"
        }
    }

    const getTransactionIcon = (type: string) => {
        if (type === "Deposit" || type === "Credit") {
            return <ArrowDownLeft className="h-4 w-4 text-green-600" />
        }
        return <ArrowUpRight className="h-4 w-4 text-red-600" />
    }

    if (loading) {
        return <div className="text-center text-muted-foreground py-4">Loading transactions...</div>
    }

    if (transactions.length === 0) {
        return (
            <div className="text-center text-muted-foreground py-8">
                <p>No transactions yet.</p>
            </div>
        )
    }

    return (
        <div className="space-y-4">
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
                                    placeholder="ID, Description or Amount"
                                    value={searchTerm}
                                    onChange={(e) => setSearchTerm(e.target.value)}
                                    className="pl-9"
                                />
                            </div>
                        </div>

                        {/* Transaction Type */}
                        <div className="space-y-2">
                            <label className="text-sm font-medium">Transaction Type</label>
                            <Select value={typeFilter} onValueChange={setTypeFilter}>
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
                        <Button variant="outline" size="sm" onClick={clearFilters} className="cursor-pointer">
                            Clear Filters
                        </Button>
                    </div>
                </CardContent>
            </Card>

            {filteredTransactions.length === 0 ? (
                <div className="text-center text-muted-foreground py-8">
                    <p>No transactions found matching your filters.</p>
                </div>
            ) : (
                <Table>
                    <TableHeader>
                        <TableRow>
                            <TableHead>Date</TableHead>
                            <TableHead>Transaction ID</TableHead>
                            <TableHead>Type</TableHead>
                            <TableHead>Description</TableHead>
                            <TableHead>Amount</TableHead>
                            <TableHead>Status</TableHead>
                            <TableHead>Balance After</TableHead>
                        </TableRow>
                    </TableHeader>
                    <TableBody>
                        {filteredTransactions.map((transaction) => (
                            <TableRow key={transaction.id}>
                                <TableCell>{new Date(transaction.transactionDate).toLocaleDateString()}</TableCell>
                                <TableCell className="font-mono text-sm">{transaction.id}</TableCell>
                                <TableCell>
                                    <div className="flex items-center gap-2">
                                        {getTransactionIcon(transaction.transactionType)}
                                        {transaction.transactionType}
                                    </div>
                                </TableCell>
                                <TableCell>{transaction.description}</TableCell>
                                <TableCell className={transaction.transactionType === "Withdrawal" || transaction.transactionType === "Debit" ? "text-red-600" : "text-green-600"}>
                                    {transaction.transactionType === "Withdrawal" || transaction.transactionType === "Debit" ? "-" : "+"}
                                    {transaction.currency} {transaction.amount.toLocaleString()}
                                </TableCell>
                                <TableCell>
                                    <Badge variant={getStatusVariant(transaction.status)}>
                                        {transaction.status}
                                    </Badge>
                                </TableCell>
                                <TableCell>
                                    {transaction.balanceAfter !== undefined
                                        ? `${transaction.currency} ${transaction.balanceAfter.toLocaleString()}`
                                        : "-"}
                                </TableCell>
                            </TableRow>
                        ))}
                    </TableBody>
                </Table>
            )}
        </div>
    )
}
