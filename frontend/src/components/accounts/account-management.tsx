"use client"

import { useEffect, useMemo, useRef, useState } from "react"
import { Header } from "@/components/layout/header"
import { Sidebar } from "@/components/layout/sidebar"
import { Button } from "@/components/ui/button"
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card"
import { Input } from "@/components/ui/input"
import { Badge } from "@/components/ui/badge"
import { Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from "@/components/ui/table"
import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogFooter,
  DialogHeader,
  DialogTitle,
} from "@/components/ui/dialog"
import { AlertDialog, AlertDialogAction, AlertDialogCancel, AlertDialogContent, AlertDialogFooter, AlertDialogHeader, AlertDialogTitle } from "@/components/ui/alert-dialog"
import { Label } from "@/components/ui/label"
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from "@/components/ui/select"
import { useAuth } from "@/components/auth/auth-provider"
import { RoleGuard } from "@/components/auth/role-guard"
import { useToast } from "@/hooks/use-toast"
import {
  ACCOUNT_STATUSES,
  ACCOUNT_TYPES,
  SUPPORTED_CURRENCIES,
  createAccount as createMockAccount,
  deleteAccount as deleteMockAccount,
  getAccountsForAgent as getMockAccountsForAgent,
  getClientDisplayName,
  getClientsForAgent,
  updateAccount as updateMockAccount,
  type Account,
  type AccountStatus,
  type AccountType,
  type Client,
} from "@/lib/mock-data/accounts"
import {
  fetchAccountsForAgent as fetchAccountsForAgentApi,
  createAccount as createAccountApi,
  updateAccount as updateAccountApi,
  deleteAccountById,
  type AccountModel,
} from "@/lib/accounts-service"
import { PlusCircle, Pencil, Trash2, Search as SearchIcon } from "lucide-react"
import { cn } from "@/lib/utils"

interface AccountManagementShellProps {
  requiredRole: "admin" | "agent"
  title: string
  description: string
}

interface AccountFormState {
  clientId: string
  accountType: AccountType | ""
  accountStatus: AccountStatus | ""
  openingDate: string
  initialDeposit: string
  currency: string
  branchId: string
}

const initialFormState: AccountFormState = {
  clientId: "",
  accountType: "",
  accountStatus: "Pending",
  openingDate: "",
  initialDeposit: "",
  currency: "SGD",
  branchId: "",
}

function normalizeKey(value?: string) {
  return value ? value.trim().toLowerCase() : ""
}

function getAgentKey(username?: string, email?: string, id?: string) {
  const normalizedUsername = normalizeKey(username)
  if (normalizedUsername) return normalizedUsername

  const normalizedEmail = normalizeKey(email?.split("@")[0] ?? email)
  if (normalizedEmail) return normalizedEmail

  return normalizeKey(id)
}

function formatCurrency(amount: number, currency: string) {
  return new Intl.NumberFormat("en-SG", {
    style: "currency",
    currency,
    minimumFractionDigits: 2,
    maximumFractionDigits: 2,
  }).format(amount)
}

function formatDate(date: string) {
  if (!date) return "-"
  const parsed = new Date(date)
  if (Number.isNaN(parsed.getTime())) return date
  return new Intl.DateTimeFormat("en-SG", { dateStyle: "medium" }).format(parsed)
}

const ACCOUNT_STATUS_VALUES: AccountStatus[] = ["Active", "Inactive", "Pending"]

function mapApiAccountToAccount(account: AccountModel): Account {
  const status = ACCOUNT_STATUS_VALUES.includes(account.accountStatus as AccountStatus)
    ? (account.accountStatus as AccountStatus)
    : "Pending"
  const typeCandidate = account.accountType as AccountType
  const type = ACCOUNT_TYPES.includes(typeCandidate) ? typeCandidate : ACCOUNT_TYPES[0]

  return {
    accountId: account.accountId,
    agentUsername: account.preferredUsername || "",
    clientId: account.clientId,
    accountType: type,
    accountStatus: status,
    openingDate: account.openingDate,
    initialDeposit: account.initialDeposit,
    currency: account.currency,
    branchId: account.branchId,
  }
}

export function AccountManagementShell({ requiredRole, title, description }: AccountManagementShellProps) {
  const { user, token } = useAuth()
  const { toast } = useToast()
  const [allAccounts, setAllAccounts] = useState<Account[]>([])
  const [clients, setClients] = useState<Client[]>([])
  const [loading, setLoading] = useState(true)
  const [searchTerm, setSearchTerm] = useState("")
  const [createOpen, setCreateOpen] = useState(false)
  const [editOpen, setEditOpen] = useState(false)
  const [deleteTarget, setDeleteTarget] = useState<Account | null>(null)
  const [activeAccount, setActiveAccount] = useState<Account | null>(null)
  const [createForm, setCreateForm] = useState<AccountFormState>(initialFormState)
  const [editForm, setEditForm] = useState<AccountFormState>(initialFormState)
  const [saving, setSaving] = useState(false)
  const agentKey = getAgentKey(user?.username, user?.email, user?.id)
  const isBackendMode = Boolean(token)
  const fallbackNotifiedRef = useRef(false)
  const canEditAccount = requiredRole === "admin" || !isBackendMode
  const canDeleteAccount = requiredRole === "admin" || !isBackendMode
// console.log(user)
  useEffect(() => {
    if (!agentKey) {
      setAllAccounts([])
      setClients([])
      setLoading(false)
      return
    }

    const loadData = async () => {
      setLoading(true)
      try {
        let accountResults: Account[] = []

        if (token) {
          try {
            const apiAccounts = await fetchAccountsForAgentApi(token)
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
        } else {
          fallbackNotifiedRef.current = false
          accountResults = await getMockAccountsForAgent(agentKey)
        }

        const clientResults = await getClientsForAgent(agentKey)

        setAllAccounts(accountResults)
        setClients(clientResults)
      } catch (error) {
        console.error("Failed to load accounts:", error)
        toast({
          title: "Unable to load accounts",
          description: "Please try again later.",
          variant: "destructive",
        })
      } finally {
        setLoading(false)
      }
    }

    loadData()
  }, [agentKey, token, toast])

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

  const handleOpenCreate = () => {
    setCreateForm({
      ...initialFormState,
      accountStatus: "Pending",
      currency: "SGD",
    })
    setCreateOpen(true)
  }

  const handleCreateChange = (field: keyof AccountFormState, value: string) => {
    setCreateForm((prev) => ({ ...prev, [field]: value }))
  }

  const handleEditChange = (field: keyof AccountFormState, value: string) => {
    setEditForm((prev) => ({ ...prev, [field]: value }))
  }

  const handleCreateSubmit = async () => {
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
      let createdAccountId: string | undefined
      if (token) {
        const created = await createAccountApi(
          {
            clientId: createForm.clientId,
            accountType: createForm.accountType as AccountType,
            accountStatus: (createForm.accountStatus || "Pending") as AccountStatus,
            openingDate: createForm.openingDate || undefined,
            initialDeposit: depositValue,
            currency: createForm.currency,
            branchId: createForm.branchId,
          },
          token,
        )

        setAllAccounts((prev) => [...prev, mapApiAccountToAccount(created)])
        createdAccountId = created.accountId
      } else {
        const created = await createMockAccount({
          agentUsername: agentKey,
          clientId: createForm.clientId,
          accountType: createForm.accountType as AccountType,
          accountStatus: (createForm.accountStatus || "Pending") as AccountStatus,
          openingDate: createForm.openingDate || undefined,
          initialDeposit: depositValue,
          currency: createForm.currency,
          branchId: createForm.branchId,
        })

        setAllAccounts((prev) => [...prev, created])
        createdAccountId = created.accountId
      }
      setCreateOpen(false)
      toast({
        title: "Account created",
        description: createdAccountId
          ? `Account ${createdAccountId} was created successfully.`
          : "Account was created successfully.",
      })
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
  }

  const handleOpenEdit = (account: Account) => {
    if (!canEditAccount) {
      toast({
        title: "Insufficient permissions",
        description: "Only admins can edit accounts when using the live service.",
        variant: "destructive",
      })
      return
    }
    setActiveAccount(account)
    setEditForm({
      clientId: account.clientId,
      accountType: account.accountType,
      accountStatus: account.accountStatus ?? "Pending",
      openingDate: account.openingDate,
      initialDeposit: account.initialDeposit.toString(),
      currency: account.currency,
      branchId: account.branchId,
    })
    setEditOpen(true)
  }

  const handleEditSubmit = async () => {
    if (!activeAccount || !canEditAccount) return

    const depositValue = Number(editForm.initialDeposit)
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
      let updatedAccount: Account

      if (token) {
        const updated = await updateAccountApi(
          activeAccount.accountId,
          {
            accountType: editForm.accountType || undefined,
            accountStatus: (editForm.accountStatus || "Pending") as AccountStatus,
            branchId: editForm.branchId || undefined,
          },
          token,
        )

        updatedAccount = mapApiAccountToAccount(updated)
      } else {
        const updated = await updateMockAccount(activeAccount.accountId, {
          accountType: editForm.accountType as AccountType,
          accountStatus: (editForm.accountStatus || "Pending") as AccountStatus,
          openingDate: editForm.openingDate || undefined,
          initialDeposit: depositValue,
          currency: editForm.currency,
          branchId: editForm.branchId,
        })

        updatedAccount = updated
      }

      setAllAccounts((prev) => prev.map((item) => (item.accountId === updatedAccount.accountId ? updatedAccount : item)))
      setEditOpen(false)
      toast({
        title: "Account updated",
        description: `Account ${updatedAccount.accountId} was updated successfully.`,
      })
    } catch (error) {
      console.error("Update account failed:", error)
      toast({
        title: "Failed to update account",
        description: error instanceof Error ? error.message : "Unexpected error occurred.",
        variant: "destructive",
      })
    } finally {
      setSaving(false)
    }
  }

  const handleConfirmDelete = async () => {
    if (!deleteTarget) return
    if (!canDeleteAccount) {
      toast({
        title: "Insufficient permissions",
        description: "Only admins can delete accounts when using the live service.",
        variant: "destructive",
      })
      setDeleteTarget(null)
      return
    }
    setSaving(true)
    try {
      if (token) {
        await deleteAccountById(deleteTarget.accountId, token)
      } else {
        await deleteMockAccount(deleteTarget.accountId)
      }
      setAllAccounts((prev) => prev.filter((item) => item.accountId !== deleteTarget.accountId))
      toast({
        title: "Account deleted",
        description: `Account ${deleteTarget.accountId} has been removed.`,
      })
    } catch (error) {
      console.error("Delete account failed:", error)
      toast({
        title: "Failed to delete account",
        description: error instanceof Error ? error.message : "Unexpected error occurred.",
        variant: "destructive",
      })
    } finally {
      setSaving(false)
      setDeleteTarget(null)
    }
  }

  return (
    <RoleGuard requiredRole={requiredRole}>
      <div className="min-h-screen bg-background">
        <Header />
        <div className="flex">
          <Sidebar />
          <main className="flex-1 p-6">
            <div className="mx-auto max-w-7xl space-y-6">
              <div className="flex flex-col gap-4 sm:flex-row sm:items-start sm:justify-between">
                <div>
                  <h1 className="text-3xl font-bold">{title}</h1>
                  <p className="text-muted-foreground">{description}</p>
                </div>
                <Button className="cursor-pointer" onClick={handleOpenCreate} disabled={!agentKey}>
                  <PlusCircle className="mr-2 h-4 w-4" />
                  Create Account
                </Button>
              </div>

              <Card>
                <CardHeader className="space-y-3">
                  <div className="flex flex-col gap-4 md:flex-row md:items-center md:justify-between">
                    <div>
                      <CardTitle>Accounts</CardTitle>
                      <CardDescription>Accounts assigned to you are listed below.</CardDescription>
                    </div>
                    <div className="relative w-full md:w-72">
                      <SearchIcon className="absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-muted-foreground" />
                      <Input
                        placeholder="Search by account, client, or branch"
                        value={searchTerm}
                        onChange={(event) => setSearchTerm(event.target.value)}
                        className="pl-9"
                      />
                    </div>
                  </div>
                  {!loading && (
                    <p className="text-sm text-muted-foreground">
                      Showing {filteredAccounts.length} {filteredAccounts.length === 1 ? "account" : "accounts"}
                    </p>
                  )}
                </CardHeader>
                <CardContent>
                  {loading ? (
                    <div className="py-8 text-center text-muted-foreground">Loading accounts...</div>
                  ) : filteredAccounts.length === 0 ? (
                    <div className="py-8 text-center text-muted-foreground">
                      No accounts yet. Start by creating a new account for one of your clients.
                    </div>
                  ) : (
                    <div className="overflow-x-auto">
                      <Table>
                        <TableHeader>
                          <TableRow>
                            <TableHead>Account ID</TableHead>
                            <TableHead>Client</TableHead>
                            <TableHead>Type</TableHead>
                            <TableHead>Status</TableHead>
                            <TableHead>Opening Date</TableHead>
                            <TableHead>Initial Deposit</TableHead>
                            <TableHead>Branch</TableHead>
                            <TableHead className="text-right">Actions</TableHead>
                          </TableRow>
                        </TableHeader>
                        <TableBody>
                          {filteredAccounts.map((account) => {
                            const clientName = clientNameMap.get(account.clientId) || getClientDisplayName(account.clientId)
                            const statusLabel = account.accountStatus ?? "Pending"
                            const statusVariant = statusLabel === "Active" ? "default" : statusLabel === "Pending" ? "outline" : "secondary"

                            return (
                              <TableRow key={account.accountId}>
                                <TableCell className="font-mono text-sm">{account.accountId}</TableCell>
                                <TableCell className="font-medium">{clientName}</TableCell>
                                <TableCell>{account.accountType}</TableCell>
                                <TableCell>
                                  <Badge variant={statusVariant as "default" | "secondary" | "outline"}>{statusLabel}</Badge>
                                </TableCell>
                                <TableCell>{formatDate(account.openingDate)}</TableCell>
                                <TableCell>{formatCurrency(account.initialDeposit, account.currency)}</TableCell>
                                <TableCell>{account.branchId}</TableCell>
                                <TableCell className="text-right">
                                  <div className="flex justify-end gap-2">
                                    <Button
                                      variant="ghost"
                                      size="sm"
                                      className="cursor-pointer"
                                      onClick={() => handleOpenEdit(account)}
                                      disabled={!canEditAccount}
                                    >
                                      <Pencil className="h-4 w-4" />
                                      <span className="sr-only">Edit account</span>
                                    </Button>
                                    <Button
                                      variant="ghost"
                                      size="sm"
                                      className="cursor-pointer text-destructive hover:text-destructive"
                                      onClick={() => setDeleteTarget(account)}
                                      disabled={!canDeleteAccount}
                                    >
                                      <Trash2 className="h-4 w-4" />
                                      <span className="sr-only">Delete account</span>
                                    </Button>
                                  </div>
                                </TableCell>
                              </TableRow>
                            )
                          })}
                        </TableBody>
                      </Table>
                    </div>
                  )}
                </CardContent>
              </Card>
            </div>
          </main>
        </div>
      </div>

      <Dialog open={createOpen} onOpenChange={setCreateOpen}>
        <DialogContent className="max-w-2xl">
          <DialogHeader>
            <DialogTitle>Create New Account</DialogTitle>
            <DialogDescription>Select a client and configure the account details.</DialogDescription>
          </DialogHeader>
          <div className="space-y-4 py-2">
            <div className="space-y-2">
              <Label htmlFor="clientId">Client *</Label>
              <Select
                value={createForm.clientId}
                onValueChange={(value) => handleCreateChange("clientId", value)}
              >
                <SelectTrigger id="clientId">
                  <SelectValue placeholder="Select client" />
                </SelectTrigger>
                <SelectContent>
                  {clients.map((client) => (
                    <SelectItem key={client.clientId} value={client.clientId}>
                      {client.firstName} {client.lastName}
                    </SelectItem>
                  ))}
                </SelectContent>
              </Select>
            </div>

            <div className="grid gap-4 md:grid-cols-2">
              <div className="space-y-2">
                <Label htmlFor="accountType">Account Type *</Label>
                <Select
                  value={createForm.accountType}
                  onValueChange={(value) => handleCreateChange("accountType", value)}
                >
                  <SelectTrigger id="accountType">
                    <SelectValue placeholder="Select type" />
                  </SelectTrigger>
                  <SelectContent>
                    {ACCOUNT_TYPES.map((type) => (
                      <SelectItem key={type} value={type}>
                        {type}
                      </SelectItem>
                    ))}
                  </SelectContent>
                </Select>
              </div>

              <div className="space-y-2">
                <Label htmlFor="accountStatus">Status</Label>
                <Select
                  value={createForm.accountStatus}
                  onValueChange={(value) => handleCreateChange("accountStatus", value)}
                >
                  <SelectTrigger id="accountStatus">
                    <SelectValue placeholder="Select status" />
                  </SelectTrigger>
                  <SelectContent>
                    {ACCOUNT_STATUSES.map((status) => (
                      <SelectItem key={status} value={status}>
                        {status}
                      </SelectItem>
                    ))}
                  </SelectContent>
                </Select>
              </div>
            </div>

            <div className="grid gap-4 md:grid-cols-2">
              <div className="space-y-2">
                <Label htmlFor="openingDate">Opening Date</Label>
                <Input
                  id="openingDate"
                  type="date"
                  value={createForm.openingDate}
                  onChange={(event) => handleCreateChange("openingDate", event.target.value)}
                />
              </div>
              <div className="space-y-2">
                <Label htmlFor="branchId">Branch ID *</Label>
                <Input
                  id="branchId"
                  value={createForm.branchId}
                  onChange={(event) => handleCreateChange("branchId", event.target.value)}
                />
              </div>
            </div>

            <div className="grid gap-4 md:grid-cols-2">
              <div className="space-y-2">
                <Label htmlFor="initialDeposit">Initial Deposit (min 0.01) *</Label>
                <Input
                  id="initialDeposit"
                  type="number"
                  step="0.01"
                  min="0.01"
                  value={createForm.initialDeposit}
                  onChange={(event) => handleCreateChange("initialDeposit", event.target.value)}
                />
              </div>
              <div className="space-y-2">
                <Label htmlFor="currency">Currency</Label>
                <Select
                  value={createForm.currency}
                  onValueChange={(value) => handleCreateChange("currency", value)}
                >
                  <SelectTrigger id="currency">
                    <SelectValue />
                  </SelectTrigger>
                  <SelectContent>
                    {SUPPORTED_CURRENCIES.map((currency) => (
                      <SelectItem key={currency} value={currency}>
                        {currency}
                      </SelectItem>
                    ))}
                  </SelectContent>
                </Select>
              </div>
            </div>
          </div>
          <DialogFooter>
            <Button variant="outline" onClick={() => setCreateOpen(false)}>
              Cancel
            </Button>
            <Button
              onClick={handleCreateSubmit}
              disabled={saving}
              className={cn("cursor-pointer", saving && "opacity-80")}
            >
              {saving ? "Saving..." : "Create Account"}
            </Button>
          </DialogFooter>
        </DialogContent>
      </Dialog>

      <Dialog open={editOpen} onOpenChange={setEditOpen}>
        <DialogContent className="max-w-2xl">
          <DialogHeader>
            <DialogTitle>Edit Account</DialogTitle>
            <DialogDescription>Update the account details below.</DialogDescription>
          </DialogHeader>
          <div className="space-y-4 py-2">
            <div className="grid gap-4 md:grid-cols-2">
              <div className="space-y-2">
                <Label htmlFor="editAccountType">Account Type *</Label>
                <Select
                  value={editForm.accountType}
                  onValueChange={(value) => handleEditChange("accountType", value)}
                >
                  <SelectTrigger id="editAccountType">
                    <SelectValue />
                  </SelectTrigger>
                  <SelectContent>
                    {ACCOUNT_TYPES.map((type) => (
                      <SelectItem key={type} value={type}>
                        {type}
                      </SelectItem>
                    ))}
                  </SelectContent>
                </Select>
              </div>
              <div className="space-y-2">
                <Label htmlFor="editAccountStatus">Status</Label>
                <Select
                  value={editForm.accountStatus}
                  onValueChange={(value) => handleEditChange("accountStatus", value)}
                >
                  <SelectTrigger id="editAccountStatus">
                    <SelectValue />
                  </SelectTrigger>
                  <SelectContent>
                    {ACCOUNT_STATUSES.map((status) => (
                      <SelectItem key={status} value={status}>
                        {status}
                      </SelectItem>
                    ))}
                  </SelectContent>
                </Select>
              </div>
            </div>

            <div className="grid gap-4 md:grid-cols-2">
              <div className="space-y-2">
                <Label htmlFor="editOpeningDate">Opening Date</Label>
                <Input
                  id="editOpeningDate"
                  type="date"
                  value={editForm.openingDate}
                  onChange={(event) => handleEditChange("openingDate", event.target.value)}
                  disabled={isBackendMode}
                />
              </div>
              <div className="space-y-2">
                <Label htmlFor="editBranchId">Branch ID *</Label>
                <Input
                  id="editBranchId"
                  value={editForm.branchId}
                  onChange={(event) => handleEditChange("branchId", event.target.value)}
                />
              </div>
            </div>

            <div className="grid gap-4 md:grid-cols-2">
              <div className="space-y-2">
                <Label htmlFor="editInitialDeposit">Initial Deposit *</Label>
                <Input
                  id="editInitialDeposit"
                  type="number"
                  step="0.01"
                  min="0.01"
                  value={editForm.initialDeposit}
                  onChange={(event) => handleEditChange("initialDeposit", event.target.value)}
                  disabled={isBackendMode}
                />
              </div>
              <div className="space-y-2">
                <Label htmlFor="editCurrency">Currency</Label>
                <Select
                  value={editForm.currency}
                  onValueChange={(value) => handleEditChange("currency", value)}
                  disabled={isBackendMode}
                >
                  <SelectTrigger id="editCurrency">
                    <SelectValue />
                  </SelectTrigger>
                  <SelectContent>
                    {SUPPORTED_CURRENCIES.map((currency) => (
                      <SelectItem key={currency} value={currency}>
                        {currency}
                      </SelectItem>
                    ))}
                  </SelectContent>
                </Select>
              </div>
            </div>
          </div>
          <DialogFooter>
            <Button variant="outline" onClick={() => setEditOpen(false)}>
              Cancel
            </Button>
            <Button
              onClick={handleEditSubmit}
              disabled={saving}
              className={cn("cursor-pointer", saving && "opacity-80")}
            >
              {saving ? "Saving..." : "Save Changes"}
            </Button>
          </DialogFooter>
        </DialogContent>
      </Dialog>

      <AlertDialog open={!!deleteTarget} onOpenChange={(open) => !open && setDeleteTarget(null)}>
        <AlertDialogContent>
          <AlertDialogHeader>
            <AlertDialogTitle>Delete account</AlertDialogTitle>
          </AlertDialogHeader>
          <p className="text-sm text-muted-foreground">
            Are you sure you want to delete account {deleteTarget?.accountId}? This action cannot be undone.
          </p>
          <AlertDialogFooter>
            <AlertDialogCancel disabled={saving}>Cancel</AlertDialogCancel>
            <AlertDialogAction
              onClick={handleConfirmDelete}
              disabled={saving || !canDeleteAccount}
              className="bg-destructive text-destructive-foreground hover:bg-destructive/90"
            >
              {saving ? "Deleting..." : "Delete"}
            </AlertDialogAction>
          </AlertDialogFooter>
        </AlertDialogContent>
      </AlertDialog>
    </RoleGuard>
  )
}
