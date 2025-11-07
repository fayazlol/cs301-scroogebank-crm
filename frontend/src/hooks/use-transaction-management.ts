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
    const normalizedQuery = searchTerm.trim().toLowerCase()
    if (!normalizedQuery) {
      return transactions
    }

    return transactions.filter((transaction) => {
      return (
        transaction.accountId.toLowerCase().includes(normalizedQuery) ||
        transaction.transactionType.toLowerCase().includes(normalizedQuery) ||
        transaction.transactionStatus.toLowerCase().includes(normalizedQuery)
      )
    })
  }, [transactions, searchTerm])

  return {
    loading,
    transactions,
    filteredTransactions,
    searchTerm,
    setSearchTerm,
    refresh: loadTransactions,
    canView,
  }
}
