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
import { getUser } from "@/lib/auth"
import { fetchClientsForAgent, deleteClient, type ClientModel } from "@/lib/clients-service"
import { CheckCircle, Edit, Eye, Trash2, XCircle } from "lucide-react"
import { useRouter } from "next/navigation"
import { useEffect, useState } from "react"

export function ClientList() {
  const [clients, setClients] = useState<ClientModel[]>([])
  const [loading, setLoading] = useState(true)
  const [deleteClientId, setDeleteClientId] = useState<string | null>(null)
  const router = useRouter()

  useEffect(() => {
    fetchClients()
  }, [])

  const fetchClients = async () => {
    try {
      setLoading(true)
      const clientsData = await fetchClientsForAgent()
      setClients(clientsData)
    } catch (error) {
      console.error("Failed to fetch clients:", error)
      setClients([])
    } finally {
      setLoading(false)
    }
  }

  const handleDelete = async (clientId: string) => {
    try {
      await deleteClient(clientId)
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
            <div className="rounded-md border overflow-x-auto">
              <Table className="min-w-[640px]">
                <TableHeader>
                  <TableRow>
                    <TableHead className="min-w-[140px]">Client ID</TableHead>
                    <TableHead className="min-w-[120px]">Name</TableHead>
                    <TableHead className="min-w-[180px]">Email</TableHead>
                    <TableHead className="min-w-[120px]">Phone</TableHead>
                    <TableHead className="min-w-[100px]">Status</TableHead>
                    <TableHead className="min-w-[80px]">Accounts</TableHead>
                    <TableHead className="text-right w-[120px] min-w-[120px]">Actions</TableHead>
                  </TableRow>
                </TableHeader>
                <TableBody>
                  {clients.map((client) => (
                    <TableRow key={client.id}>
                      <TableCell className="font-mono text-sm">{client.id}</TableCell>
                      <TableCell className="font-medium">
                        {client.firstName} {client.lastName}
                      </TableCell>
                      <TableCell className="break-words">{client.email}</TableCell>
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
                          <Button 
                            variant="ghost" 
                            size="sm" 
                            onClick={() => router.push(`/agent/clients/view?id=${client.id}`)}
                            className="cursor-pointer"
                          >
                            <Eye className="h-4 w-4" />
                            <span className="sr-only">View client</span>
                          </Button>
                          <Button
                            variant="ghost"
                            size="sm"
                            onClick={() => router.push(`/agent/clients/edit?id=${client.id}`)}
                            className="cursor-pointer"
                          >
                            <Edit className="h-4 w-4" />
                            <span className="sr-only">Edit client</span>
                          </Button>
                          <Button 
                            variant="ghost" 
                            size="sm" 
                            onClick={() => setDeleteClientId(client.id)}
                            className="cursor-pointer"
                          >
                            <Trash2 className="h-4 w-4" />
                            <span className="sr-only">Delete client</span>
                          </Button>
                        </div>
                      </TableCell>
                    </TableRow>
                  ))}
                </TableBody>
              </Table>
            </div>
          )}
        </CardContent>
      </Card>

      <AlertDialog open={!!deleteClientId} onOpenChange={() => setDeleteClientId(null)}>
        <AlertDialogContent>
          <AlertDialogHeader>
            <AlertDialogTitle>Are you sure?</AlertDialogTitle>
            <AlertDialogDescription>
              The client profile will no longer be accessible, but will be kept for compliance and auditing purposes. This action cannot be undone.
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
