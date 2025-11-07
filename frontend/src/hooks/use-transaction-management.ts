"use client"

import { useCallback, useEffect, useMemo, useRef, useState } from "react"
import { fetchTransactionsForAgent, fetchAllTransactions, type TransactionModel } from "@/lib/transactions-service"
import type { useToast } from "@/hooks/use-toast"

type ToastFn = ReturnType<typeof useToast>["toast"]

interface UseTransactionManagementArgs {
  agentKey: string | undefined
  toast: ToastFn
}

interface UseTransactionManagementResult {
  loading: boolean
  transactions: TransactionModel[]
  filteredTransactions: TransactionModel[]
  searchTerm: string
  setSearchTerm: (value: string) => void
  typeFilter: string
  setTypeFilter: (value: string) => void
  statusFilter: string
  setStatusFilter: (value: string) => void
  dateFrom: string
  setDateFrom: (value: string) => void
  dateTo: string
  setDateTo: (value: string) => void
  minAmount: string
  setMinAmount: (value: string) => void
  maxAmount: string
  setMaxAmount: (value: string) => void
  clearFilters: () => void
  refresh: () => Promise<void>
  canView: boolean
}

export function useTransactionManagement({
  agentKey,
  toast,
}: UseTransactionManagementArgs): UseTransactionManagementResult {
  const fallbackNotifiedRef = useRef(false)
  const [transactions, setTransactions] = useState<TransactionModel[]>([])
  const [loading, setLoading] = useState(true)
  const [searchTerm, setSearchTerm] = useState("")
  const [typeFilter, setTypeFilter] = useState<string>("all")
  const [statusFilter, setStatusFilter] = useState<string>("all")
  const [dateFrom, setDateFrom] = useState("")
  const [dateTo, setDateTo] = useState("")
  const [minAmount, setMinAmount] = useState("")
  const [maxAmount, setMaxAmount] = useState("")

  const canView = Boolean(agentKey)

  const loadTransactions = useCallback(async () => {
    if (!agentKey) {
      setTransactions([])
      setLoading(false)
      return
    }

    setLoading(true)
    try {
      // const results = await fetchTransactionsForAgent()
      const results = await fetchAllTransactions()
      setTransactions(results)
      fallbackNotifiedRef.current = false
    } catch (error) {
      console.error("Failed to load transactions:", error)
      if (!fallbackNotifiedRef.current) {
        toast({
          title: "Unable to load transactions",
          description: error instanceof Error ? error.message : "Please try again later.",
          variant: "destructive",
        })
        fallbackNotifiedRef.current = true
      }
      setTransactions([])
    } finally {
      setLoading(false)
    }
  }, [agentKey, toast])

  useEffect(() => {
    loadTransactions()
  }, [loadTransactions])

  const filteredTransactions = useMemo(() => {
    let filtered = [...transactions]

    // Search filter (ID or amount)
    if (searchTerm) {
      const query = searchTerm.toLowerCase()
      filtered = filtered.filter((transaction) => {
        const matchesId = transaction.id.toLowerCase().includes(query)
        const matchesAmount = transaction.transactionAmount.toString().includes(query)
        const matchesReceiver = transaction.receiver.toLowerCase().includes(query)
        return matchesId || matchesAmount || matchesReceiver
      })
    }

    // Type filter
    if (typeFilter !== "all") {
      filtered = filtered.filter(
        (transaction) => transaction.transactionType.toLowerCase() === typeFilter.toLowerCase()
      )
    }

    // Status filter
    if (statusFilter !== "all") {
      filtered = filtered.filter(
        (transaction) => transaction.transactionStatus.toLowerCase() === statusFilter.toLowerCase()
      )
    }

    // Date range filter
    if (dateFrom) {
      filtered = filtered.filter((transaction) => new Date(transaction.transactionDate) >= new Date(dateFrom))
    }

    if (dateTo) {
      filtered = filtered.filter((transaction) => new Date(transaction.transactionDate) <= new Date(dateTo))
    }

    // Amount range filter
    if (minAmount) {
      const min = Number.parseFloat(minAmount)
      if (!Number.isNaN(min)) {
        filtered = filtered.filter((transaction) => transaction.transactionAmount >= min)
      }
    }

    if (maxAmount) {
      const max = Number.parseFloat(maxAmount)
      if (!Number.isNaN(max)) {
        filtered = filtered.filter((transaction) => transaction.transactionAmount <= max)
      }
    }

    return filtered
  }, [transactions, searchTerm, typeFilter, statusFilter, dateFrom, dateTo, minAmount, maxAmount])

  const clearFilters = useCallback(() => {
    setSearchTerm("")
    setTypeFilter("all")
    setStatusFilter("all")
    setDateFrom("")
    setDateTo("")
    setMinAmount("")
    setMaxAmount("")
  }, [])

  return {
    loading,
    transactions,
    filteredTransactions,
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
    refresh: loadTransactions,
    canView,
  }
}
