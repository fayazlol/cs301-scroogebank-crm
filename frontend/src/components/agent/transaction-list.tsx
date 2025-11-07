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
    account_id: string
    receiver: string
    transaction: string
    amount: number
    date: string
    status: string
}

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

            await new Promise(resolve => setTimeout(resolve, 300))

            const backendUrl = process.env.NEXT_PUBLIC_BACKEND_URL
            const response = await fetch(`${backendUrl}/api/transaction?account_id=${accountId}`, {
              credentials: 'include',
            })
            if (!response.ok) {
              throw new Error("Failed to fetch transactions")
            }
            const data = await response.json()
            const transactionList = Array.isArray(data) ? data : (data.transactions || [])
            setTransactions(transactionList)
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
                const matchesAmount = transaction.amount.toString().includes(query)
                return matchesId || matchesAmount
            })
        }

        // Type filter
        if (typeFilter !== "all") {
            filtered = filtered.filter(transaction =>
                transaction.transaction.toLowerCase() === typeFilter.toLowerCase()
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
                new Date(transaction.date) >= new Date(dateFrom)
            )
        }

        if (dateTo) {
            filtered = filtered.filter(transaction =>
                new Date(transaction.date) <= new Date(dateTo)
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
                            <TableHead>Receiver/Sender</TableHead>
                            <TableHead>Amount</TableHead>
                            <TableHead>Status</TableHead>
                        </TableRow>
                    </TableHeader>
                    <TableBody>
                        {filteredTransactions.map((transaction) => (
                            <TableRow key={transaction.id}>
                                <TableCell>{new Date(transaction.date).toLocaleDateString()}</TableCell>
                                <TableCell className="font-mono text-sm">{transaction.id}</TableCell>
                                <TableCell>
                                    <div className="flex items-center gap-2">
                                        {getTransactionIcon(transaction.transaction)}
                                        {transaction.transaction}
                                    </div>
                                </TableCell>
                                <TableCell>{transaction.receiver}</TableCell>
                                <TableCell className={transaction.transaction === "Withdrawal" || transaction.transaction === "Debit" ? "text-red-600" : "text-green-600"}>
                                    {transaction.transaction === "Withdrawal" || transaction.transaction === "Debit" ? "-" : "+"}
                                    ${transaction.amount.toLocaleString('en-US', { minimumFractionDigits: 2, maximumFractionDigits: 2 })}                                
                                </TableCell>
                                <TableCell>
                                    <Badge variant={getStatusVariant(transaction.status)}>
                                        {transaction.status}
                                    </Badge>
                                </TableCell>
                            </TableRow>
                        ))}
                    </TableBody>
                </Table>
            )}
        </div>
    )
}
