"use client"

import { useState, useEffect } from "react"
import { useRouter } from "next/navigation"
import { Header } from "@/components/layout/header"
import { Sidebar } from "@/components/layout/sidebar"
import { UserPlus, Search, Pencil } from "lucide-react"
import { Button } from "@/components/ui/button"
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card"
import { Input } from "@/components/ui/input"
import { Label } from "@/components/ui/label"
import { Badge } from "@/components/ui/badge"
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from "@/components/ui/select"
import { Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from "@/components/ui/table"
import { Filter, X, ChevronDown } from "lucide-react"
import { Dialog, DialogContent, DialogDescription, DialogHeader, DialogTitle } from "@/components/ui/dialog"
import { UserManagementDialog } from "@/components/admin/user-management-dialog"
import { UserEditDialog } from "@/components/admin/user-edit-dialog"
import { RoleGuard } from "@/components/auth/role-guard"
import { apiClient } from "@/lib/api-client"
import { getUser } from "@/lib/auth"

// Backend user interface
interface BackendUser {
  id?: string
  username: string
  given_name: string
  family_name: string
  email: string
  role: string
  enabled?: boolean
}

// Frontend user interface
interface User {
  id: string
  username: string // Store username separately for API calls
  name: string
  email: string
  role: string
  status: string
}

export default function ManageUsersPage() {
  const router = useRouter()
  const [isCreateDialogOpen, setIsCreateDialogOpen] = useState(false)
  const [searchQuery, setSearchQuery] = useState("")
  const [showUserDialog, setShowUserDialog] = useState(false)
  const [users, setUsers] = useState<User[]>([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState<string | null>(null)
  const [editUserOpen, setEditUserOpen] = useState(false)
  const [selectedUser, setSelectedUser] = useState<BackendUser | null>(null)
  const [roleFilter, setRoleFilter] = useState<string | null>(null)
  const [statusFilter, setStatusFilter] = useState<string | null>(null)
  const [filterOpen, setFilterOpen] = useState(false)
  const [sidebarOpen, setSidebarOpen] = useState(false)
  const [currentPage, setCurrentPage] = useState(1)
  const usersPerPage = 10
  
  // Get current user to check if they are RootAdmin
  const currentUser = typeof window !== "undefined" ? getUser() : null
  const isRootAdmin = currentUser?.username === "RootAdmin"

  useEffect(() => {
    fetchUsers()
  }, [])
  
  // Reset to page 1 when filters change
  useEffect(() => {
    setCurrentPage(1)
  }, [searchQuery, roleFilter, statusFilter])
  
  // Filter users based on search and filters
  const filteredUsers = users.filter((user) => {
    // Search filter
    if (searchQuery) {
      const query = searchQuery.toLowerCase()
      const matchesSearch =
        user.name.toLowerCase().includes(query) ||
        user.email.toLowerCase().includes(query) ||
        user.username.toLowerCase().includes(query)
      if (!matchesSearch) return false
    }
    
    // Role filter
    if (roleFilter && user.role !== roleFilter) return false
    
    // Status filter
    if (statusFilter && user.status !== statusFilter) return false
    
    return true
  })
  
  // Calculate pagination
  const totalPages = Math.max(1, Math.ceil(filteredUsers.length / usersPerPage))
  
  // Reset to page 1 if current page is out of bounds
  useEffect(() => {
    if (currentPage > totalPages && totalPages > 0) {
      setCurrentPage(1)
    }
  }, [totalPages, currentPage])
  
  const startIndex = (currentPage - 1) * usersPerPage
  const endIndex = startIndex + usersPerPage
  const paginatedUsers = filteredUsers.slice(startIndex, endIndex)
  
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

  const fetchUsers = async () => {
    try {
      setLoading(true)
      setError(null)
      const response = await apiClient.get<BackendUser[]>("/api/users")
      
      if (response.error) {
        setError(response.error)
        return
      }

      if (response.data) {
        // Get current user to determine filtering rules
        const currentUser = typeof window !== "undefined" ? getUser() : null
        const isRootAdmin = currentUser?.username === "RootAdmin"
        
        // Map backend format to frontend format and apply filters
        const mappedUsers: User[] = response.data
          .filter((backendUser) => {
            // Always hide RootAdmin from table
            if (backendUser.username === "RootAdmin") return false
            
            // Regular admins can only view agents
            if (!isRootAdmin && currentUser?.role === "admin") {
              return backendUser.role.toLowerCase() === "agent"
            }
            
            // RootAdmin can see all users (except RootAdmin, already filtered)
            return true
          })
          .map((backendUser) => ({
            id: backendUser.id || backendUser.username,
            username: backendUser.username, // Store actual username for API calls
            name: `${backendUser.given_name} ${backendUser.family_name}`,
            email: backendUser.email,
            role: backendUser.role.charAt(0).toUpperCase() + backendUser.role.slice(1), // Capitalize first letter
            status: backendUser.enabled !== false ? "Active" : "Disabled", // Use enabled field from backend
          }))
        setUsers(mappedUsers)
      }
    } catch (err) {
      console.error("Failed to fetch users:", err)
      setError("Failed to load users. Please try again later.")
    } finally {
      setLoading(false)
    }
  }

  return (
    <RoleGuard requiredRole="admin">
      <div className="min-h-screen bg-background">
        <Header onMenuToggle={() => setSidebarOpen(!sidebarOpen)} isMenuOpen={sidebarOpen} />
        <div className="flex">
          <Sidebar isOpen={sidebarOpen} onClose={() => setSidebarOpen(false)} />
          <main className="flex-1 p-3 sm:p-6 overflow-x-hidden">
            <div className="mx-auto max-w-7xl w-full">
              {/* Header Section */}
              <div className="mb-4 sm:mb-8 flex flex-col sm:flex-row sm:items-start sm:justify-between gap-4">
                <div className="flex-1 min-w-0">
                  <h1 className="text-2xl sm:text-3xl font-bold truncate">Manage Users</h1>
                  <p className="mt-2 text-sm sm:text-base text-muted-foreground">
                    Create, view, update, and manage access for all Agents and Administrators
                  </p>
                </div> 
                <Button 
                  onClick={() => setShowUserDialog(true)} 
                  className="cursor-pointer w-full sm:w-auto flex-shrink-0"
                >
                  <UserPlus className="h-4 w-4 mr-2 flex-shrink-0" />
                  <span className="truncate">Add New User</span>
                </Button>
              </div>

              {/* Main Content Card */}
              <Card>
                <CardHeader>
                  <CardTitle>Users</CardTitle>
                  <CardDescription>Manage user accounts and permissions for your CRM system</CardDescription>
                </CardHeader>
                <CardContent>
                  {/* Search and Filter Bar */}
                  <div className="mb-4 sm:mb-6 flex flex-col sm:flex-row gap-3">
                    <div className="relative flex-1 min-w-0">
                      <Search className="absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-muted-foreground" />
                      <Input
                        placeholder="Search by name, email, or username..."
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
                        {(roleFilter || statusFilter) && (
                          <span className="ml-1 rounded-full bg-primary px-2 py-0.5 text-xs text-primary-foreground flex-shrink-0">
                            {(roleFilter ? 1 : 0) + (statusFilter ? 1 : 0)}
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
                                <h4 className="font-medium text-sm">Filter Users</h4>
                                {(roleFilter || statusFilter) && (
                                  <Button
                                    variant="ghost"
                                    size="sm"
                                    onClick={() => {
                                      setRoleFilter(null)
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
                                  <Label className="text-sm font-medium">Role</Label>
                                  <Select
                                    value={roleFilter || "all"}
                                    onValueChange={(value) => setRoleFilter(value === "all" ? null : value)}
                                  >
                                    <SelectTrigger>
                                      <SelectValue />
                                    </SelectTrigger>
                                    <SelectContent>
                                      <SelectItem value="all">All Roles</SelectItem>
                                      {isRootAdmin && (
                                        <SelectItem value="Admin">Administrator</SelectItem>
                                      )}
                                      <SelectItem value="Agent">Agent</SelectItem>
                                    </SelectContent>
                                  </Select>
                                </div>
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
                                      <SelectItem value="Active">Active</SelectItem>
                                      <SelectItem value="Disabled">Disabled</SelectItem>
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

                  {/* Loading State */}
                  {loading && (
                    <div className="text-center py-8 text-muted-foreground">Loading users...</div>
                  )}

                  {/* Error State */}
                  {error && !loading && (
                    <div className="text-center py-8">
                      <p className="text-destructive mb-4">{error}</p>
                      <Button onClick={fetchUsers} variant="outline">
                        Retry
                      </Button>
                    </div>
                  )}

                  {/* Data Table */}
                  {!loading && !error && (
                    <>
                      {/* Total User Count */}
                      <div className="mb-4 text-sm text-muted-foreground">
                        {filteredUsers.length === users.length ? (
                          <span>Total: {users.length} {users.length === 1 ? 'user' : 'users'}</span>
                        ) : (
                          <span>
                            Showing {filteredUsers.length} of {users.length} {users.length === 1 ? 'user' : 'users'}
                          </span>
                        )}
                      </div>
                      
                      {/* Table View - Responsive with horizontal scroll on mobile */}
                      <div className="rounded-md border overflow-x-auto">
                        <Table className="min-w-[640px]">
                          <TableHeader>
                            <TableRow>
                              <TableHead className="min-w-[120px]">Name</TableHead>
                              <TableHead className="min-w-[100px]">Username</TableHead>
                              <TableHead className="min-w-[180px]">Email</TableHead>
                              <TableHead className="min-w-[80px]">Role</TableHead>
                              <TableHead className="min-w-[80px]">Status</TableHead>
                              <TableHead className="w-[70px] min-w-[70px]">Actions</TableHead>
                            </TableRow>
                          </TableHeader>
                          <TableBody>
                            {paginatedUsers.map((user) => (
                                <TableRow key={user.id}>
                                  <TableCell className="font-medium">{user.name}</TableCell>
                                  <TableCell className="font-mono text-sm">{user.username}</TableCell>
                                  <TableCell className="break-words">{user.email}</TableCell>
                                  <TableCell>{user.role}</TableCell>
                                  <TableCell>
                                    <Badge
                                      variant={user.status === "Active" ? "default" : "secondary"}
                                      className={
                                        user.status === "Active"
                                          ? "bg-green-100 text-green-700 hover:bg-green-100"
                                          : "bg-red-100 text-red-700 hover:bg-red-100"
                                      }
                                    >
                                      {user.status}
                                    </Badge>
                                  </TableCell>
                                  <TableCell>
                                    {/* Show edit button only if:
                                        - User is not RootAdmin (RootAdmin cannot be edited)
                                        - User is not disabled (when viewing as RootAdmin, disabled users cannot be edited)
                                        - AND (User is not an admin OR current user is RootAdmin) */}
                                    {(() => {
                                      const isUserRootAdmin = user.username === "RootAdmin"
                                      const isUserDisabled = user.status === "Disabled"
                                      const canEditBasedOnRole = user.role.toLowerCase() !== "admin" || isRootAdmin
                                      const shouldShowEdit = !isUserRootAdmin && !(isRootAdmin && isUserDisabled) && canEditBasedOnRole
                                      
                                      return shouldShowEdit ? (
                                        <Button
                                          variant="ghost"
                                          size="icon"
                                          onClick={async () => {
                                            // Fetch full user data to get all fields including username
                                            try {
                                              const response = await apiClient.get<BackendUser>(`/api/users/${user.username}`)
                                              if (response.data) {
                                                setSelectedUser(response.data)
                                                setEditUserOpen(true)
                                              } else {
                                                // Fallback: reconstruct from available data
                                                const backend = {
                                                  id: user.id,
                                                  username: user.username,
                                                  given_name: user.name.split(" ")[0] || "",
                                                  family_name: user.name.split(" ").slice(1).join(" ") || "",
                                                  email: user.email,
                                                  role: user.role.toLowerCase(),
                                                } as BackendUser
                                                setSelectedUser(backend)
                                                setEditUserOpen(true)
                                              }
                                            } catch (err) {
                                              console.error("Failed to fetch user details:", err)
                                              // Fallback: use stored username
                                              const backend = {
                                                id: user.id,
                                                username: user.username,
                                                given_name: user.name.split(" ")[0] || "",
                                                family_name: user.name.split(" ").slice(1).join(" ") || "",
                                                email: user.email,
                                                role: user.role.toLowerCase(),
                                              } as BackendUser
                                              setSelectedUser(backend)
                                              setEditUserOpen(true)
                                            }
                                          }}
                                        >
                                          <Pencil className="h-4 w-4" />
                                          <span className="sr-only">Edit user</span>
                                        </Button>
                                      ) : null
                                    })()}
                                  </TableCell>
                                </TableRow>
                              ))}
                            {paginatedUsers.length === 0 && (
                              <TableRow>
                                <TableCell colSpan={6} className="text-center py-8 text-muted-foreground">
                                  No users found
                                </TableCell>
                              </TableRow>
                            )}
                          </TableBody>
                        </Table>
                      </div>
                      
                      {/* Pagination Controls */}
                      {!loading && !error && filteredUsers.length > 0 && (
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

              {/* Create User Dialog */}
              <Dialog open={isCreateDialogOpen} onOpenChange={setIsCreateDialogOpen}>
                <DialogContent>
                  <DialogHeader>
                    <DialogTitle>Add New User</DialogTitle>
                    <DialogDescription>
                      Create a new user account for your CRM system. This is a placeholder dialog.
                    </DialogDescription>
                  </DialogHeader>
                  <div className="py-4">
                    <p className="text-sm text-muted-foreground">
                      User creation form would go here with fields for name, email, role, and initial password.
                    </p>
                  </div>
                </DialogContent>
              </Dialog>
            </div>
          </main>
        </div>

        <UserManagementDialog 
          open={showUserDialog} 
          onOpenChange={setShowUserDialog}
          onSuccess={() => {
            fetchUsers()
            setShowUserDialog(false)
          }}
        />

        <UserEditDialog
          open={editUserOpen}
          user={selectedUser ? {
            id: selectedUser.id,
            username: selectedUser.username || selectedUser.id || "",
            given_name: selectedUser.given_name,
            family_name: selectedUser.family_name,
            email: selectedUser.email,
            role: (selectedUser.role as any) || "agent",
            enabled: selectedUser.enabled,
          } : null}
          onOpenChange={(open) => {
            setEditUserOpen(open)
            if (!open) setSelectedUser(null)
          }}
          onSaved={() => {
            fetchUsers()
          }}
          onDisabled={() => {
            fetchUsers()
          }}
        />
      </div>
    </RoleGuard>
  )
}
