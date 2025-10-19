"use client"

import { useState } from "react"
import { useRouter } from "next/dist/client/components/navigation"
import { Header } from "@/components/layout/header"
import { Sidebar } from "@/components/layout/sidebar"
import { UserPlus, MoreHorizontal, Search } from "lucide-react"
import { Button } from "@/components/ui/button"
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card"
import { Input } from "@/components/ui/input"
import { Badge } from "@/components/ui/badge"
import { Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from "@/components/ui/table"
import { DropdownMenu, DropdownMenuContent, DropdownMenuItem, DropdownMenuTrigger } from "@/components/ui/dropdown-menu"
import { Dialog, DialogContent, DialogDescription, DialogHeader, DialogTitle } from "@/components/ui/dialog"
import { UserManagementDialog } from "@/components/admin/user-management-dialog"
import { RoleGuard } from "@/components/auth/role-guard"

// Placeholder data for CRM users
const users = [
  {
    id: 1,
    name: "Sarah Johnson",
    email: "sarah.johnson@company.com",
    role: "Admin",
    status: "Active",
  },
  {
    id: 2,
    name: "Michael Chen",
    email: "michael.chen@company.com",
    role: "Agent",
    status: "Active",
  },
  {
    id: 3,
    name: "Emily Rodriguez",
    email: "emily.rodriguez@company.com",
    role: "Agent",
    status: "Disabled",
  },
  {
    id: 4,
    name: "David Thompson",
    email: "david.thompson@company.com",
    role: "Admin",
    status: "Active",
  },
  {
    id: 5,
    name: "Jessica Williams",
    email: "jessica.williams@company.com",
    role: "Agent",
    status: "Active",
  },
  {
    id: 6,
    name: "Robert Martinez",
    email: "robert.martinez@company.com",
    role: "Agent",
    status: "Disabled",
  },
  {
    id: 7,
    name: "Amanda Foster",
    email: "amanda.foster@company.com",
    role: "Admin",
    status: "Active",
  },
  {
    id: 8,
    name: "Christopher Lee",
    email: "christopher.lee@company.com",
    role: "Agent",
    status: "Active",
  },
]

export default function ManageUsersPage() {
  const router = useRouter()
  const [isCreateDialogOpen, setIsCreateDialogOpen] = useState(false)
  const [searchQuery, setSearchQuery] = useState("")
  const [showUserDialog, setShowUserDialog] = useState(false)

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
                        placeholder="Search by name or email..."
                        value={searchQuery}
                        onChange={(e) => setSearchQuery(e.target.value)}
                        className="pl-9"
                      />
                    </div>
                    <Button variant="outline">Filter</Button>
                  </div>

                  {/* Data Table */}
                  <div className="rounded-md border">
                    <Table>
                      <TableHeader>
                        <TableRow>
                          <TableHead>Name</TableHead>
                          <TableHead>Email</TableHead>
                          <TableHead>Role</TableHead>
                          <TableHead>Status</TableHead>
                          <TableHead className="w-[70px]">Actions</TableHead>
                        </TableRow>
                      </TableHeader>
                      <TableBody>
                        {users.map((user) => (
                          <TableRow key={user.id}>
                            <TableCell className="font-medium">{user.name}</TableCell>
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
                                  <DropdownMenuItem onClick={() => router.push(`/admin/users/${user.id}/edit`)}>
                                    Edit User
                                  </DropdownMenuItem>
                                  <DropdownMenuItem>
                                    {user.status === "Active" ? "Disable User" : "Enable User"}
                                  </DropdownMenuItem>
                                  <DropdownMenuItem>Reset Password</DropdownMenuItem>
                                </DropdownMenuContent>
                              </DropdownMenu>
                            </TableCell>
                          </TableRow>
                        ))}
                      </TableBody>
                    </Table>
                  </div>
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

        <UserManagementDialog open={showUserDialog} onOpenChange={setShowUserDialog} />
      </div>
    </RoleGuard>
  )
}
