"use client"

import { useState, useEffect } from "react"
import { useRouter } from "next/dist/client/components/navigation"
import { Header } from "@/components/layout/header"
import { Sidebar } from "@/components/layout/sidebar"
import { UserPlus, MoreHorizontal, Search } from "lucide-react"
import { Button } from "@/components/ui/button"
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card"
import { Input } from "@/components/ui/input"
import { Label } from "@/components/ui/label"
import { Badge } from "@/components/ui/badge"
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from "@/components/ui/select"
import { Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from "@/components/ui/table"
import { DropdownMenu, DropdownMenuContent, DropdownMenuItem, DropdownMenuTrigger } from "@/components/ui/dropdown-menu"
import { Popover, PopoverContent, PopoverTrigger } from "@/components/ui/popover"
import { Filter } from "lucide-react"
import { Dialog, DialogContent, DialogDescription, DialogHeader, DialogTitle } from "@/components/ui/dialog"
import { UserManagementDialog } from "@/components/admin/user-management-dialog"
import { UserEditDialog } from "@/components/admin/user-edit-dialog"
import { RoleGuard } from "@/components/auth/role-guard"
import { apiClient } from "@/lib/api-client"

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

  useEffect(() => {
    fetchUsers()
  }, [])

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
        // Map backend format to frontend format
        const mappedUsers: User[] = response.data.map((backendUser) => ({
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
        <Header />
        <div className="flex">
          <Sidebar />
          <main className="flex-1 p-6">
            <div className="mx-auto max-w-7xl">
              {/* Header Section */}
              <div className="mb-8 flex items-start justify-between">
                <div>
                  <h1 className="text-3xl font-bold">Manage Users</h1>
                  <p className="mt-2 text-muted-foreground">
                    Create, view, update, and manage access for all Agents and Administrators
                  </p>
                </div> 
                <Button onClick={() => setShowUserDialog(true)} className="cursor-pointer">
                  <UserPlus className="h-4 w-4 mr-2" />
                  Add New User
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
                  <div className="mb-6 flex gap-4">
                    <div className="relative flex-1">
                      <Search className="absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-muted-foreground" />
                      <Input
                        placeholder="Search by name, email, or username..."
                        value={searchQuery}
                        onChange={(e) => setSearchQuery(e.target.value)}
                        className="pl-9"
                      />
                    </div>
                    <Popover>
                      <PopoverTrigger asChild>
                        <Button variant="outline" className="gap-2">
                          <Filter className="h-4 w-4" />
                          Filter
                          {(roleFilter || statusFilter) && (
                            <span className="ml-1 rounded-full bg-primary px-2 py-0.5 text-xs text-primary-foreground">
                              {(roleFilter ? 1 : 0) + (statusFilter ? 1 : 0)}
                            </span>
                          )}
                        </Button>
                      </PopoverTrigger>
                      <PopoverContent className="w-64" align="end">
                        <div className="space-y-4">
                          <div className="flex items-center justify-between">
                            <h4 className="font-medium">Filters</h4>
                            {(roleFilter || statusFilter) && (
                              <Button
                                variant="ghost"
                                size="sm"
                                onClick={() => {
                                  setRoleFilter(null)
                                  setStatusFilter(null)
                                }}
                                className="h-8 px-2 text-xs"
                              >
                                Clear
                              </Button>
                            )}
                          </div>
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
                                <SelectItem value="Admin">Administrator</SelectItem>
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
                      </PopoverContent>
                    </Popover>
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
                    <div className="rounded-md border">
                      <Table>
                        <TableHeader>
                          <TableRow>
                            <TableHead>Name</TableHead>
                            <TableHead>Username</TableHead>
                            <TableHead>Email</TableHead>
                            <TableHead>Role</TableHead>
                            <TableHead>Status</TableHead>
                            <TableHead className="w-[70px]">Actions</TableHead>
                          </TableRow>
                        </TableHeader>
                        <TableBody>
                          {users
                            .filter((user) => {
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
                            .map((user) => (
                              <TableRow key={user.id}>
                                <TableCell className="font-medium">{user.name}</TableCell>
                                <TableCell className="font-mono text-sm">{user.username}</TableCell>
                                <TableCell>{user.email}</TableCell>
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
                                  <DropdownMenu>
                                    <DropdownMenuTrigger asChild>
                                      <Button variant="ghost" size="icon">
                                        <MoreHorizontal className="h-4 w-4" />
                                        <span className="sr-only">Open menu</span>
                                      </Button>
                                    </DropdownMenuTrigger>
                                    <DropdownMenuContent align="end">
                                      <DropdownMenuItem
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
                                        Edit User
                                      </DropdownMenuItem>
                                      {user.username !== "RootAdmin" && (
                                        <DropdownMenuItem>
                                          {user.status === "Active" ? "Disable User" : "Enable User"}
                                        </DropdownMenuItem>
                                      )}
                                    </DropdownMenuContent>
                                  </DropdownMenu>
                                </TableCell>
                              </TableRow>
                            ))}
                          {users.filter((user) => {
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
                            }).length === 0 && (
                            <TableRow>
                              <TableCell colSpan={6} className="text-center py-8 text-muted-foreground">
                                No users found
                              </TableCell>
                            </TableRow>
                          )}
                        </TableBody>
                      </Table>
                    </div>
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
