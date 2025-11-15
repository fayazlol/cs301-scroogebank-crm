"use client"

import { useCallback, useEffect, useMemo, useRef, useState } from "react"
import {
  getAccountsForAgent as getMockAccountsForAgent,
  getClientDisplayName,
  getClientsForAgent as getMockClientsForAgent,
  type Account,
  type Client,
} from "@/lib/mock-data/accounts"
import {
  createAccount as createAccountApi,
  deleteAccountById,
  fetchAccountsForAgent as fetchAccountsForAgentApi,
  updateAccountStatus as updateAccountStatusApi,
} from "@/lib/accounts-service"
import { fetchClientsForAgent as fetchClientsForAgentApi, type ClientModel } from "@/lib/clients-service"
import { initialAccountFormState, mapApiAccountToAccount, type AccountFormState } from "@/components/accounts/account-utils"
import type { useToast } from "@/hooks/use-toast"

type ToastFn = ReturnType<typeof useToast>["toast"]

interface UseAccountManagementArgs {
  agentKey: string | undefined
  toast: ToastFn
}

interface UseAccountManagementResult {
  loading: boolean
  clients: Client[]
  filteredAccounts: Account[]
  clientNameMap: Map<string, string>
  searchTerm: string
  setSearchTerm: (value: string) => void
  createState: {
    open: boolean
    openDialog: () => void
    closeDialog: () => void
    form: AccountFormState
    setField: (field: keyof AccountFormState, value: string) => void
    submit: () => Promise<void>
  }
  deleteState: {
    target: Account | null
    requestDelete: (account: Account) => void
    cancel: () => void
    confirm: () => Promise<void>
  }
  updateStatusState: {
    target: Account | null
    requestStatusUpdate: (account: Account) => void
    cancel: () => void
    confirm: (accountId: string, newStatus: string) => Promise<void>
  }
  saving: boolean
  canManage: boolean
}

export function useAccountManagement({ agentKey, toast }: UseAccountManagementArgs): UseAccountManagementResult {
  const fallbackNotifiedRef = useRef(false)
  const [allAccounts, setAllAccounts] = useState<Account[]>([])
  const [clients, setClients] = useState<Client[]>([])
  const [loading, setLoading] = useState(true)
  const [searchTerm, setSearchTerm] = useState("")
  const [createOpen, setCreateOpen] = useState(false)
  const [createForm, setCreateForm] = useState<AccountFormState>(initialAccountFormState)
  const [deleteTarget, setDeleteTarget] = useState<Account | null>(null)
  const [updateStatusTarget, setUpdateStatusTarget] = useState<Account | null>(null)
  const [saving, setSaving] = useState(false)

  const canManage = Boolean(agentKey)

  useEffect(() => {
    if (!agentKey) {
      setAllAccounts([])
      setClients([])
      setLoading(false)
      return
    }

    let isMounted = true

    const loadData = async () => {
      setLoading(true)
      try {
        let accountResults: Account[] = []
        let clientResults: Client[] = []

        try {
          const apiAccounts = await fetchAccountsForAgentApi()
          accountResults = apiAccounts.map(mapApiAccountToAccount)
          fallbackNotifiedRef.current = false
        } catch (apiError) {
          console.error("Failed to load accounts from service:", apiError)
          if (!fallbackNotifiedRef.current) {
            toast({
              title: "Unable to reach accounts service",
              description: "Showing mock data instead.",
              variant: "destructive",
            })
            fallbackNotifiedRef.current = true
          }
          accountResults = await getMockAccountsForAgent(agentKey)
        }

        try {
          const apiClients = await fetchClientsForAgentApi()
          // Convert API ClientModel to mock Client interface
          clientResults = apiClients.map((client) => ({
            clientId: client.id,
            firstName: client.firstName,
            lastName: client.lastName,
            dateOfBirth: "", // Not provided by API
            gender: "Prefer not to say" as const,
            email: client.email,
            phoneNumber: client.phoneNumber,
            address: "", // Not provided by API
            city: "", // Not provided by API
            state: "", // Not provided by API
            country: "", // Not provided by API
            postalCode: "", // Not provided by API
            agentId: client.agentId,
            verificationStatus: client.verificationStatus,
            createdAt: new Date().toISOString(),
            updatedAt: new Date().toISOString(),
            isActive: true,
          }))
        } catch (clientError) {
          console.error("Failed to load clients from service:", clientError)
          // Fall back to mock clients on error
          clientResults = await getMockClientsForAgent(agentKey)
        }

        if (!isMounted) return

        setAllAccounts(accountResults)
        setClients(clientResults)
      } catch (error) {
        console.error("Failed to load accounts:", error)
        if (!fallbackNotifiedRef.current) {
          toast({
            title: "Unable to load accounts",
            description: "Please try again later.",
            variant: "destructive",
          })
        }
      } finally {
        if (isMounted) {
          setLoading(false)
        }
      }
    }

    loadData()

    return () => {
      isMounted = false
    }
  }, [agentKey, toast])

  const clientNameMap = useMemo(() => {
    const map = new Map<string, string>()
    clients.forEach((client) => {
      map.set(client.clientId, `${client.firstName} ${client.lastName}`)
    })
    return map
  }, [clients])

  const filteredAccounts = useMemo(() => {
    const normalizedQuery = searchTerm.trim().toLowerCase()
    if (!normalizedQuery) {
      return allAccounts
    }

    return allAccounts.filter((account) => {
      const clientName = clientNameMap.get(account.clientId) || getClientDisplayName(account.clientId)
      return (
        account.accountId.toLowerCase().includes(normalizedQuery) ||
        account.clientId.toLowerCase().includes(normalizedQuery) ||
        clientName.toLowerCase().includes(normalizedQuery) ||
        account.accountType.toLowerCase().includes(normalizedQuery) ||
        (account.accountStatus ?? "").toLowerCase().includes(normalizedQuery) ||
        account.branchId.toLowerCase().includes(normalizedQuery)
      )
    })
  }, [allAccounts, clientNameMap, searchTerm])

  const openCreateDialog = useCallback(() => {
    setCreateForm(initialAccountFormState)
    setCreateOpen(true)
  }, [])

  const closeCreateDialog = useCallback(() => {
    setCreateOpen(false)
  }, [])

  const setField = useCallback((field: keyof AccountFormState, value: string) => {
    setCreateForm((prev) => ({ ...prev, [field]: value }))
  }, [])

  const submitCreate = useCallback(async () => {
    if (!agentKey) return
    if (!createForm.clientId || !createForm.accountType || !createForm.initialDeposit || !createForm.branchId) {
      toast({
        title: "Missing information",
        description: "Please complete all required fields before creating an account.",
        variant: "destructive",
      })
      return
    }

    const depositValue = Number(createForm.initialDeposit)
    if (Number.isNaN(depositValue) || depositValue <= 0) {
      toast({
        title: "Invalid deposit",
        description: "Initial deposit must be a positive amount.",
        variant: "destructive",
      })
      return
    }

    setSaving(true)
    try {
      const created = await createAccountApi({
        clientId: createForm.clientId,
        accountType: createForm.accountType,
        accountStatus: (createForm.accountStatus || "Pending") as string,
        openingDate: createForm.openingDate || undefined,
        initialDeposit: depositValue,
        currency: createForm.currency,
        branchId: createForm.branchId,
      })

      const createdAccount = mapApiAccountToAccount(created)
      setAllAccounts((prev) => [...prev, createdAccount])
      toast({
        title: "Account created",
        description: createdAccount.accountId
          ? `Account ${createdAccount.accountId} was created successfully.`
          : "Account was created successfully.",
      })
      closeCreateDialog()
    } catch (error) {
      console.error("Create account failed:", error)
      toast({
        title: "Failed to create account",
        description: error instanceof Error ? error.message : "Unexpected error occurred.",
        variant: "destructive",
      })
    } finally {
      setSaving(false)
    }
  }, [agentKey, closeCreateDialog, createForm, toast])

  const requestDelete = useCallback((account: Account) => {
    setDeleteTarget(account)
  }, [])

  const cancelDelete = useCallback(() => {
    setDeleteTarget(null)
  }, [])

  const confirmDelete = useCallback(async () => {
    if (!deleteTarget) return
    setSaving(true)
    try {
      await deleteAccountById(deleteTarget.accountId)
      setAllAccounts((prev) => prev.filter((item) => item.accountId !== deleteTarget.accountId))
      toast({
        title: "Account deleted",
        description: `Account ${deleteTarget.accountId} has been removed.`,
      })
      cancelDelete()
    } catch (error) {
      console.error("Delete account failed:", error)
      toast({
        title: "Failed to delete account",
        description: error instanceof Error ? error.message : "Unexpected error occurred.",
        variant: "destructive",
      })
    } finally {
      setSaving(false)
    }
  }, [cancelDelete, deleteTarget, toast])

  const requestStatusUpdate = useCallback((account: Account) => {
    setUpdateStatusTarget(account)
  }, [])

  const cancelStatusUpdate = useCallback(() => {
    setUpdateStatusTarget(null)
  }, [])

  const confirmStatusUpdate = useCallback(async (accountId: string, newStatus: string) => {
    setSaving(true)
    try {
      const updatedAccount = await updateAccountStatusApi(accountId, newStatus)
      const mapped = mapApiAccountToAccount(updatedAccount)
      setAllAccounts((prev) => prev.map((item) => (item.accountId === accountId ? mapped : item)))
      toast({
        title: "Status updated",
        description: `Account ${accountId} status changed to ${newStatus}.`,
      })
      cancelStatusUpdate()
    } catch (error) {
      console.error("Update account status failed:", error)
      toast({
        title: "Failed to update status",
        description: error instanceof Error ? error.message : "Unexpected error occurred.",
        variant: "destructive",
      })
    } finally {
      setSaving(false)
    }
  }, [cancelStatusUpdate, toast])

  return {
    loading,
    clients,
    filteredAccounts,
    clientNameMap,
    searchTerm,
    setSearchTerm,
    createState: {
      open: createOpen,
      openDialog: openCreateDialog,
      closeDialog: closeCreateDialog,
      form: createForm,
      setField,
      submit: submitCreate,
    },
    deleteState: {
      target: deleteTarget,
      requestDelete,
      cancel: cancelDelete,
      confirm: confirmDelete,
    },
    updateStatusState: {
      target: updateStatusTarget,
      requestStatusUpdate,
      cancel: cancelStatusUpdate,
      confirm: confirmStatusUpdate,
    },
    saving,
    canManage,
  }
}
