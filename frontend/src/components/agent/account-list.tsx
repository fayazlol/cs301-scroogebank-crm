"use client"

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
import { Badge } from "@/components/ui/badge"
import { Button } from "@/components/ui/button"
import { Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from "@/components/ui/table"
import { useToast } from "@/hooks/use-toast"
import { Building2, Eye, Trash2 } from "lucide-react"
import { useRouter } from "next/navigation"
import { useEffect, useState } from "react"

interface Account {
  id: string
  accountType: string
  accountStatus: string
  openingDate: string
  initialDeposit: number
  currency: string
  branchId: string
}

// Dummy account data for testing
const DUMMY_ACCOUNTS: { [clientId: string]: Account[] } = {
  "C001": [
    {
      id: "A001",
      accountType: "Savings",
      accountStatus: "Active",
      openingDate: "2024-01-15",
      initialDeposit: 5000,
      currency: "SGD",
      branchId: "SG-001",
    },
    {
      id: "A002",
      accountType: "Checking",
      accountStatus: "Active",
      openingDate: "2024-02-20",
      initialDeposit: 2000,
      currency: "SGD",
      branchId: "SG-001",
    },
  ],
  "C002": [
    {
      id: "A003",
      accountType: "Savings",
      accountStatus: "Active",
      openingDate: "2024-03-10",
      initialDeposit: 3000,
      currency: "SGD",
      branchId: "SG-002",
    },
  ],
}

export function AccountList({ clientId }: { clientId: string }) {
  const [accounts, setAccounts] = useState<Account[]>([])
  const [loading, setLoading] = useState(true)
  const [deleteAccountId, setDeleteAccountId] = useState<string | null>(null)
  const router = useRouter()
  const { toast } = useToast()

  useEffect(() => {
    fetchAccounts()
  }, [clientId])

  const fetchAccounts = async () => {
    try {
      setLoading(true)

      // Use dummy data for now (remove this when API is ready)
      const dummyAccounts = DUMMY_ACCOUNTS[clientId] || []
      setAccounts(dummyAccounts)

      // Uncomment this when API is ready:
      // const response = await apiClient.get<Account[]>(`/api/accounts?clientId=${clientId}`)
      // if (response.data) {
      //   setAccounts(response.data)
      // }
    } catch (error) {
      console.error("Failed to fetch accounts:", error)
      toast({
        title: "Error",
        description: "Failed to load accounts. Please try again.",
        variant: "destructive",
      })
      setAccounts([])
    } finally {
      setLoading(false)
    }
  }

  const handleDelete = async (accountId: string) => {
    try {
      // Simulate delete (remove this when API is ready)
      await new Promise(resolve => setTimeout(resolve, 500))
      console.log('Deleted account:', accountId)

      // Uncomment this when API is ready:
      // await apiClient.delete(`/api/accounts/${accountId}`)

      toast({
        title: "Success",
        description: "Account deleted successfully.",
      })
      await fetchAccounts()
    } catch (error) {
      console.error("Failed to delete account:", error)
      toast({
        title: "Error",
        description: "Failed to delete account. Please try again.",
        variant: "destructive",
      })
    }
    setDeleteAccountId(null)
  }

  const getStatusVariant = (status: string) => {
    switch (status) {
      case "Active":
        return "default"
      case "Inactive":
        return "secondary"
      case "Closed":
        return "destructive"
      default:
        return "secondary"
    }
  }

  if (loading) {
    return <div className="text-center text-muted-foreground py-4">Loading accounts...</div>
  }

  if (accounts.length === 0) {
    return (
      <div className="text-center text-muted-foreground py-8">
        <Building2 className="h-12 w-12 mx-auto mb-4 opacity-50" />
        <p>No accounts yet. Create one to get started.</p>
      </div>
    )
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
            <TableRow key={account.id}>
              <TableCell className="font-mono text-sm">{account.id}</TableCell>
              <TableCell>{account.accountType}</TableCell>
              <TableCell>
                <Badge variant={getStatusVariant(account.accountStatus)}>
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
                    onClick={() => router.push(`/agent/clients/view/account?clientId=${clientId}&accountId=${account.id}`)}
                  >
                    <Eye className="h-4 w-4" />
                  </Button>
                  <Button
                    variant="ghost"
                    size="sm"
                    className="cursor-pointer text-destructive hover:text-destructive"
                    onClick={() => setDeleteAccountId(account.id)}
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
            <AlertDialogAction
              onClick={() => deleteAccountId && handleDelete(deleteAccountId)}
              className="bg-destructive text-white hover:bg-red-700 font-semibold px-6 py-2.5 rounded-md shadow hover:shadow-lg transform hover:scale-[1.02] transition-all duration-150"
            >
              Delete
            </AlertDialogAction>
          </AlertDialogFooter>
        </AlertDialogContent>
      </AlertDialog>
    </>
  )
}
