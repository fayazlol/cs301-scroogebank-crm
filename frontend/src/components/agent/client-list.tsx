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
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card"
import { Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from "@/components/ui/table"
import { apiClient } from "@/lib/api-client"
import { getUser } from "@/lib/auth"
import { ShieldCheck, CheckCircle, Edit, Eye, Trash2, XCircle } from "lucide-react"
import { useRouter } from "next/navigation"
import { useEffect, useState } from "react"

interface Client {
  id: string
  agentId: string
  firstName: string
  lastName: string
  email: string
  phoneNumber: string
  verificationStatus: "Pending" | "Verified" | "Rejected"
  accountCount: number
}

export function ClientList() {
  const [clients, setClients] = useState<Client[]>([])
  const [loading, setLoading] = useState(true)
  const [deleteClientId, setDeleteClientId] = useState<string | null>(null)
  const router = useRouter()

  useEffect(() => {
    // Dummy data - replace with fetchClients() when API is ready
    const user = getUser()
    const currentAgentId = "agent-001" //user?.id || "agent-001" // Default for testing

    // All dummy clients (simulating database)
    const ALL_DUMMY_CLIENTS = [
      {
        id: "C001",
        agentId: "agent-001",
        firstName: "Alice",
        lastName: "Johnson",
        email: "alice.johnson@email.com",
        phoneNumber: "+6591234567",
        verificationStatus: "Verified" as const,
        accountCount: 2,
      },
      {
        id: "C002",
        agentId: "agent-001",
        firstName: "Bob",
        lastName: "James",
        email: "bob.james@email.com",
        phoneNumber: "+6591234567",
        verificationStatus: "Pending" as const,
        accountCount: 2,
      },
      {
        id: "C003",
        agentId: "agent-002",
        firstName: "Charlie",
        lastName: "Brown",
        email: "charlie.brown@email.com",
        phoneNumber: "+6591234568",
        verificationStatus: "Verified" as const,
        accountCount: 1,
      },
    ]

    // Filter clients for current agent only
    const agentClients = ALL_DUMMY_CLIENTS.filter(client => client.agentId === currentAgentId)
    setClients(agentClients)
    setLoading(false)

    // fetchClients() // Uncomment when API is ready
  }, [])

  const fetchClients = async () => {
    try {
      const user = getUser()
      const response = await apiClient.get<Client[]>(`/api/clients?agentId=${user?.id}`)
      if (response.data) {
        setClients(response.data)
      }
    } catch (error) {
      console.error("Failed to fetch clients:", error)
    } finally {
      setLoading(false)
    }
  }

  const handleDelete = async (clientId: string) => {
    try {
      await apiClient.delete(`/api/clients/${clientId}`)
      await fetchClients()
    } catch (error) {
      console.error("Failed to delete client:", error)
    }
    setDeleteClientId(null)
  }

  const getStatusColor = (status: string) => {
    switch (status) {
      case "Verified":
        return "bg-green-500/10 text-green-700 dark:text-green-400"
      case "Pending":
        return "bg-yellow-500/10 text-yellow-700 dark:text-yellow-400"
      case "Rejected":
        return "bg-red-500/10 text-red-700 dark:text-red-400"
      default:
        return "bg-gray-500/10 text-gray-700 dark:text-gray-400"
    }
  }

  return (
    <>
      <Card>
        <CardHeader>
          <CardTitle>My Clients</CardTitle>
        </CardHeader>
        <CardContent>
          {loading ? (
            <div className="text-center text-muted-foreground py-8">Loading clients...</div>
          ) : clients.length === 0 ? (
            <div className="text-center text-muted-foreground py-8">
              No clients yet. Create your first client to get started.
            </div>
          ) : (
            <Table>
              <TableHeader>
                <TableRow>
                  <TableHead>Client ID</TableHead>
                  <TableHead>Name</TableHead>
                  <TableHead>Email</TableHead>
                  <TableHead>Phone</TableHead>
                  <TableHead>Status</TableHead>
                  <TableHead>Accounts</TableHead>
                  <TableHead className="text-right">Actions</TableHead>
                </TableRow>
              </TableHeader>
              <TableBody>
                {clients.map((client) => (
                  <TableRow key={client.id}>
                    <TableCell className="font-mono text-sm">{client.id}</TableCell>
                    <TableCell className="font-medium">
                      {client.firstName} {client.lastName}
                    </TableCell>
                    <TableCell>{client.email}</TableCell>
                    <TableCell>{client.phoneNumber}</TableCell>
                    <TableCell>
                      <Badge className={getStatusColor(client.verificationStatus)}>
                        {client.verificationStatus === "Verified" && <CheckCircle className="h-3 w-3 mr-1" />}
                        {client.verificationStatus === "Rejected" && <XCircle className="h-3 w-3 mr-1" />}
                        {client.verificationStatus}
                      </Badge>
                    </TableCell>
                    <TableCell>{client.accountCount}</TableCell>
                    <TableCell className="text-right">
                      <div className="flex justify-end gap-2">
                        {client.verificationStatus === "Pending" && (
                          <Button variant="ghost" size="sm">
                            <ShieldCheck className="h-4 w-4" />
                          </Button>
                        )}
                        <Button variant="ghost" size="sm" onClick={() => router.push(`/agent/clients/view?id=${client.id}`)}>
                          <Eye className="h-4 w-4" />
                        </Button>
                        <Button
                          variant="ghost"
                          size="sm"
                          onClick={() => router.push(`/agent/clients/edit?id=${client.id}`)}
                        >
                          <Edit className="h-4 w-4" />
                        </Button>
                        <Button variant="ghost" size="sm" onClick={() => setDeleteClientId(client.id)}>
                          <Trash2 className="h-4 w-4" />
                        </Button>
                      </div>
                    </TableCell>
                  </TableRow>
                ))}
              </TableBody>
            </Table>
          )}
        </CardContent>
      </Card>

      <AlertDialog open={!!deleteClientId} onOpenChange={() => setDeleteClientId(null)}>
        <AlertDialogContent>
          <AlertDialogHeader>
            <AlertDialogTitle>Are you sure?</AlertDialogTitle>
            <AlertDialogDescription>
              This action cannot be undone. This will permanently delete the client profile and all associated accounts.
            </AlertDialogDescription>
          </AlertDialogHeader>
          <AlertDialogFooter>
            <AlertDialogCancel>Cancel</AlertDialogCancel>
            <AlertDialogAction
              onClick={() => deleteClientId && handleDelete(deleteClientId)}
              className="font-semibold px-6 py-2.5 rounded-md shadow hover:shadow-lg transform hover:scale-[1.02] transition-all duration-150"
            >
              Delete
            </AlertDialogAction>
          </AlertDialogFooter>
        </AlertDialogContent>
      </AlertDialog>
    </>
  )
}
