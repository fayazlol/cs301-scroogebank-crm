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
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card"
import { Input } from "@/components/ui/input"
import { Label } from "@/components/ui/label"
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from "@/components/ui/select"
import { Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from "@/components/ui/table"
import { fetchClientsForAgent, deleteClient, type ClientModel } from "@/lib/clients-service"
import { CheckCircle, Edit, Eye, Filter, Search, Trash2, X, XCircle, ChevronDown } from "lucide-react"
import { useRouter } from "next/navigation"
import { useEffect, useState } from "react"

export function ClientList() {
  const [clients, setClients] = useState<ClientModel[]>([])
  const [loading, setLoading] = useState(true)
  const [deleteClientId, setDeleteClientId] = useState<string | null>(null)
  const [searchQuery, setSearchQuery] = useState("")
  const [statusFilter, setStatusFilter] = useState<string | null>(null)
  const [filterOpen, setFilterOpen] = useState(false)
  const [currentPage, setCurrentPage] = useState(1)
  const clientsPerPage = 10
  const router = useRouter()

  useEffect(() => {
    fetchClients()
  }, [])
  
  // Reset to page 1 when filters change
  useEffect(() => {
    setCurrentPage(1)
  }, [searchQuery, statusFilter])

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

  // Filter clients based on search query and status
  const filteredClients = clients.filter((client) => {
    // Search filter
    if (searchQuery) {
      const query = searchQuery.toLowerCase()
      const matchesSearch =
        client.id.toLowerCase().includes(query) ||
        `${client.firstName} ${client.lastName}`.toLowerCase().includes(query) ||
        client.email.toLowerCase().includes(query) ||
        (client.phoneNumber && client.phoneNumber.toLowerCase().includes(query))
      if (!matchesSearch) return false
    }

    // Status filter
    if (statusFilter && client.verificationStatus !== statusFilter) return false

    return true
  })
  
  // Calculate pagination
  const totalPages = Math.max(1, Math.ceil(filteredClients.length / clientsPerPage))
  
  // Reset to page 1 if current page is out of bounds
  useEffect(() => {
    if (currentPage > totalPages && totalPages > 0) {
      setCurrentPage(1)
    }
  }, [totalPages, currentPage])
  
  const startIndex = (currentPage - 1) * clientsPerPage
  const endIndex = startIndex + clientsPerPage
  const paginatedClients = filteredClients.slice(startIndex, endIndex)
  
  // Pagination handlers
  const goToNextPage = () => {
    if (currentPage < totalPages) {
      setCurrentPage(currentPage + 1)
    }
  }
  
  const goToPreviousPage = () => {
    if (currentPage > 1) {
      setCurrentPage(currentPage - 1)
    }
  }

  return (
    <>
      <Card>
        <CardHeader>
          <CardTitle>My Clients</CardTitle>
          <CardDescription>Clients assigned to you are listed below</CardDescription>
        </CardHeader>
        <CardContent>
          {/* Search and Filter Bar */}
          <div className="mb-4 sm:mb-6 flex flex-col sm:flex-row gap-3">
            <div className="relative flex-1 min-w-0">
              <Search className="absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-muted-foreground" />
              <Input
                placeholder="Search by client ID, name, email, or phone..."
                value={searchQuery}
                onChange={(e) => setSearchQuery(e.target.value)}
                className="pl-9 text-sm sm:text-base w-full"
              />
            </div>
            {/* Custom Filter Dropdown */}
            <div className="relative flex-shrink-0">
              <Button
                variant="outline"
                onClick={() => setFilterOpen(!filterOpen)}
                className="gap-2 w-full sm:w-auto min-w-[120px]"
              >
                <Filter className="h-4 w-4 flex-shrink-0" />
                <span className="truncate">Filters</span>
                {statusFilter && (
                  <span className="ml-1 rounded-full bg-primary px-2 py-0.5 text-xs text-primary-foreground flex-shrink-0">
                    1
                  </span>
                )}
                <ChevronDown className={`h-4 w-4 transition-transform flex-shrink-0 ${filterOpen ? 'rotate-180' : ''}`} />
              </Button>
              {filterOpen && (
                <>
                  {/* Backdrop to close on outside click */}
                  <div
                    className="fixed inset-0 z-40"
                    onClick={() => setFilterOpen(false)}
                  />
                  {/* Dropdown content */}
                  <div className="absolute right-0 sm:right-0 left-0 sm:left-auto top-full mt-2 z-50 w-full sm:w-80 max-w-[calc(100vw-1.5rem)] sm:max-w-none rounded-md border bg-popover p-4 shadow-md">
                    <div className="space-y-4">
                      <div className="flex items-center justify-between">
                        <h4 className="font-medium text-sm">Filter Clients</h4>
                        {statusFilter && (
                          <Button
                            variant="ghost"
                            size="sm"
                            onClick={() => {
                              setStatusFilter(null)
                            }}
                            className="h-7 px-2 text-xs text-muted-foreground hover:text-foreground"
                          >
                            <X className="h-3 w-3 mr-1" />
                            Clear all
                          </Button>
                        )}
                      </div>
                      <div className="space-y-3">
                        <div className="space-y-2">
                          <Label className="text-sm font-medium">Status</Label>
                          <Select
                            value={statusFilter || "all"}
                            onValueChange={(value) => setStatusFilter(value === "all" ? null : value)}
                          >
                            <SelectTrigger>
                              <SelectValue />
                            </SelectTrigger>
                            <SelectContent>
                              <SelectItem value="all">All Status</SelectItem>
                              <SelectItem value="Verified">Verified</SelectItem>
                              <SelectItem value="Pending">Pending</SelectItem>
                              <SelectItem value="Rejected">Rejected</SelectItem>
                            </SelectContent>
                          </Select>
                        </div>
                      </div>
                    </div>
                  </div>
                </>
              )}
            </div>
          </div>

          {/* Showing count */}
          {!loading && (
            <div className="mb-4 text-sm text-muted-foreground">
              {filteredClients.length === clients.length ? (
                <span>Total: {clients.length} {clients.length === 1 ? 'client' : 'clients'}</span>
              ) : (
                <span>
                  Showing {filteredClients.length} of {clients.length} {clients.length === 1 ? 'client' : 'clients'}
                </span>
              )}
            </div>
          )}

          {loading ? (
            <div className="text-center text-muted-foreground py-8">Loading clients...</div>
          ) : clients.length === 0 ? (
            <div className="text-center text-muted-foreground py-8">
              No clients yet. Create your first client to get started.
            </div>
          ) : filteredClients.length === 0 ? (
            <div className="text-center text-muted-foreground py-8">
              No clients found matching your search criteria.
            </div>
          ) : (
            <>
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
                    {paginatedClients.map((client) => (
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
                  {paginatedClients.length === 0 && (
                    <TableRow>
                      <TableCell colSpan={7} className="text-center py-8 text-muted-foreground">
                        No clients found
                      </TableCell>
                    </TableRow>
                  )}
                </TableBody>
              </Table>
              </div>
              
              {/* Pagination Controls */}
              {filteredClients.length > 0 && (
                <div className="mt-4 flex items-center justify-center gap-2 py-3 px-4 border-t">
                  <Button
                    variant="outline"
                    size="sm"
                    onClick={goToPreviousPage}
                    disabled={currentPage === 1}
                  >
                    Previous
                  </Button>

                  <span className="text-sm text-muted-foreground">
                    Page {currentPage} of {totalPages}
                  </span>

                  <Button
                    variant="outline"
                    size="sm"
                    onClick={goToNextPage}
                    disabled={currentPage === totalPages}
                  >
                    Next
                  </Button>
                </div>
              )}
            </>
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
