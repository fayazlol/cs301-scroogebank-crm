"use client"

import { useEffect, useState } from "react"
import { Badge } from "@/components/ui/badge"
import { Button } from "@/components/ui/button"
import { Trash2, Eye } from "lucide-react"
import { useRouter } from "next/navigation"
import { useAuth } from "@/components/auth/auth-provider"
import {
  AlertDialog,
  AlertDialogAction,
  AlertDialogCancel,
  AlertDialogContent,
  AlertDialogDescription,
  AlertDialogFooter,
  AlertDialogHeader,
  AlertDialogTitle,
} from "@/components/ui/alert-dialog"
import { Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from "@/components/ui/table"
import { deleteAccountById, fetchAccountsForClient, type AccountModel } from "@/lib/accounts-service"

interface Account extends AccountModel {}

export function AccountList({ clientId }: { clientId: string }) {
  const [accounts, setAccounts] = useState<Account[]>([])
  const [loading, setLoading] = useState(true)
  const [deleteAccountId, setDeleteAccountId] = useState<string | null>(null)
  const router = useRouter()
  const { token } = useAuth()

  useEffect(() => {
    const fetchAccounts = async () => {
      if (!token) {
        setAccounts([])
        setLoading(false)
        return
      }

      setLoading(true)
      try {
        const data = await fetchAccountsForClient(clientId, token)
        setAccounts(data)
      } catch (error) {
        console.error("Failed to fetch accounts:", error)
        setAccounts([])
      } finally {
        setLoading(false)
      }
    }

    fetchAccounts().catch((error) => {
      console.error("Unexpected error fetching accounts:", error)
      setLoading(false)
    })
  }, [clientId, token])

  const handleDelete = async (accountId: string) => {
    try {
      if (!token) {
        throw new Error("Missing authentication token")
      }
      await deleteAccountById(accountId, token)
      const updated = await fetchAccountsForClient(clientId, token)
      setAccounts(updated)
    } catch (error) {
      console.error("Failed to delete account:", error)
    }
    setDeleteAccountId(null)
  }

  if (loading) {
    return <div className="text-center text-muted-foreground py-4">Loading accounts...</div>
  }

  if (accounts.length === 0) {
    return <div className="text-center text-muted-foreground py-4">No accounts yet. Create one to get started.</div>
  }

  return (
    <>
      <Table>
        <TableHeader>
          <TableRow>
            <TableHead>Account ID</TableHead>
            <TableHead>Type</TableHead>
            <TableHead>Status</TableHead>
            <TableHead>Opening Date</TableHead>
            <TableHead>Initial Deposit</TableHead>
            <TableHead>Branch</TableHead>
            <TableHead className="text-right">Actions</TableHead>
          </TableRow>
        </TableHeader>
        <TableBody>
          {accounts.map((account) => (
            <TableRow key={account.accountId}>
              <TableCell className="font-mono text-sm">{account.accountId}</TableCell>
              <TableCell>{account.accountType}</TableCell>
              <TableCell>
                <Badge variant={account.accountStatus === "Active" ? "default" : "secondary"}>
                  {account.accountStatus}
                </Badge>
              </TableCell>
              <TableCell>{new Date(account.openingDate).toLocaleDateString()}</TableCell>
              <TableCell>
                {account.currency} {account.initialDeposit.toLocaleString()}
              </TableCell>
              <TableCell>{account.branchId}</TableCell>
              <TableCell className="text-right">
                <div className="flex justify-end gap-2">
                  <Button
                    variant="ghost"
                    size="sm"
                    className="cursor-pointer"
                    onClick={() => router.push(`/agent/clients/${clientId}/accounts/${account.accountId}/transactions`)}
                  >
                    <Eye className="h-4 w-4" />
                  </Button>
                  <Button 
                    variant="ghost"
                    size="sm"
                    className="cursor-pointer"
                    onClick={() => setDeleteAccountId(account.accountId)}
                  >
                    <Trash2 className="h-4 w-4" />
                  </Button>
                </div>
              </TableCell>
            </TableRow>
          ))}
        </TableBody>
      </Table>

      <AlertDialog open={!!deleteAccountId} onOpenChange={() => setDeleteAccountId(null)}>
        <AlertDialogContent>
          <AlertDialogHeader>
            <AlertDialogTitle>Are you sure?</AlertDialogTitle>
            <AlertDialogDescription>
              This action cannot be undone. This will permanently delete the account.
            </AlertDialogDescription>
          </AlertDialogHeader>
          <AlertDialogFooter>
            <AlertDialogCancel>Cancel</AlertDialogCancel>
            <AlertDialogAction onClick={() => deleteAccountId && handleDelete(deleteAccountId)}>
              Delete
            </AlertDialogAction>
          </AlertDialogFooter>
        </AlertDialogContent>
      </AlertDialog>
    </>
  )
}
