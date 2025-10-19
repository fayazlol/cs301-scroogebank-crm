"use client"

import { useEffect, useState } from "react"
import { Header } from "@/components/layout/header"
import { Sidebar } from "@/components/layout/sidebar"
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card"
import { Button } from "@/components/ui/button"
import { Badge } from "@/components/ui/badge"
import { ArrowLeft, CheckCircle, XCircle, Building2, Plus, User, Mail, Phone, MapPin } from "lucide-react"
import { useRouter, useParams } from "next/navigation"
import { CreateAccountDialog } from "@/components/agent/create-account-dialog"
import { AccountList } from "@/components/agent/account-list"
import { RoleGuard } from "@/components/auth/role-guard"

interface Client {
  id: string
  firstName: string
  lastName: string
  dateOfBirth: string
  gender: string
  email: string
  phoneNumber: string
  address: string
  city: string
  state: string
  country: string
  postalCode: string
  verificationStatus: "Pending" | "Verified" | "Rejected"
  accountCount: number
}

export default function ClientDetailPage() {
  const params = useParams()
  const id = params.clientId as string
  const router = useRouter()
  const [client, setClient] = useState<Client | null>(null)
  const [loading, setLoading] = useState(true)
  const [showAccountDialog, setShowAccountDialog] = useState(false)
  const [refreshKey, setRefreshKey] = useState(0)

   useEffect(() => {
    if (id) {
      fetchClient()
    } else {
      setLoading(false)
    }
  }, [id, refreshKey])

  const fetchClient = async () => {
    try {
      const response = await fetch(`/api/clients/${id}`)
      const data = await response.json()
      setClient(data)
    } catch (error) {
      console.error("Failed to fetch client:", error)
    } finally {
      setLoading(false)
    }
  }

  const handleVerify = async () => {
    try {
      await fetch(`/api/clients/${id}/verify`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ status: "Verified" }),
      })
      await fetchClient()
    } catch (error) {
      console.error("Failed to verify client:", error)
    }
  }

  if (loading) {
    return (
      <div className="min-h-screen bg-background">
        <Header />
        <main className="p-6">
          <div className="text-center text-muted-foreground">Loading client details...</div>
        </main>
      </div>
    )
  }

  if (!client) {
    return (
      <div className="min-h-screen bg-background">
        <Header />
        <main className="p-6">
          <div className="text-center text-muted-foreground">Client not found</div>
        </main>
      </div>
    )
  }

  return (
    <RoleGuard requiredRole="agent">
      <div className="min-h-screen bg-background">
        <Header />
        <div className="flex">
          <Sidebar />
            <main className="flex-1 p-6">
              <div className="max-w-7xl mx-auto space-y-6">
                <div className="flex items-start justify-between">
                  <div className="flex items-center gap-4">
                    <Button variant="ghost" size="sm" className="cursor-pointer" onClick={() => router.back()}>
                      <ArrowLeft className="h-4 w-4 mr-2" />
                      Back
                    </Button>
                  </div>

                <div className="flex justify-end">
                  <div className="flex gap-2">
                    {client.verificationStatus === "Pending" && (
                      <Button onClick={handleVerify}>
                        <CheckCircle className="h-4 w-4 mr-2" />
                        Verify Client
                      </Button>
                    )}
                    <Button variant="outline" className="cursor-pointer" onClick={() => setShowAccountDialog(true)}>
                      <Plus className="h-4 w-4 mr-2" />
                      Add Account
                    </Button>
                  </div>
                </div>
              </div>

              <div className="grid gap-6 md:grid-cols-2">
                <Card>
                  <CardHeader>
                    <CardTitle className="flex items-center gap-2">
                      <User className="h-5 w-5" />
                      Personal Information
                    </CardTitle>
                    <CardDescription>Client's personal details</CardDescription>
                  </CardHeader>
                  <CardContent className="space-y-4">
                    <div className="grid grid-cols-2 gap-4">
                      <div>
                        <p className="text-sm text-muted-foreground">Client ID</p>
                        <p className="font-medium font-mono">{client.id}</p>
                      </div>
                      <div>
                        <p className="text-sm text-muted-foreground">Status</p>
                        <Badge className="bg-green-500/10 text-green-700">{client.verificationStatus}</Badge>
                      </div>
                    </div>
                    <div className="grid grid-cols-2 gap-4">
                      <div>
                        <p className="text-sm text-muted-foreground">First Name</p>
                        <p className="font-medium">{client.firstName}</p>
                      </div>
                      <div>
                        <p className="text-sm text-muted-foreground">Last Name</p>
                        <p className="font-medium">{client.lastName}</p>
                      </div>
                    </div>
                    <div className="grid grid-cols-2 gap-4">
                      <div>
                        <p className="text-sm text-muted-foreground">Date of Birth</p>
                        <p className="font-medium">{new Date(client.dateOfBirth).toLocaleDateString()}</p>
                      </div>
                      <div>
                        <p className="text-sm text-muted-foreground">Gender</p>
                        <p className="font-medium">{client.gender}</p>
                      </div>
                    </div>
                  </CardContent>
                </Card>

                <Card>
                  <CardHeader>
                    <CardTitle>Contact Information</CardTitle>
                    <CardDescription>How to reach the client</CardDescription>
                  </CardHeader>
                  <CardContent className="space-y-4">
                    <div className="flex items-start gap-3">
                      <Mail className="h-4 w-4 text-muted-foreground mt-1" />
                      <div>
                        <p className="text-sm text-muted-foreground">Email</p>
                        <p className="font-medium">{client.email}</p>
                      </div>
                    </div>
                    <div className="flex items-start gap-3">
                      <Phone className="h-4 w-4 text-muted-foreground mt-1" />
                      <div>
                        <p className="text-sm text-muted-foreground">Phone Number</p>
                        <p className="font-medium">{client.phoneNumber}</p>
                      </div>
                    </div>
                    <div className="flex items-start gap-3">
                      <MapPin className="h-4 w-4 text-muted-foreground mt-1" />
                      <div>
                        <p className="text-sm text-muted-foreground">Address</p>
                        <p className="font-medium">
                          {client.address}, {client.city}, {client.state}
                        </p>
                        <p className="font-medium">
                          {client.country} {client.postalCode}
                        </p>
                      </div>
                    </div>
                  </CardContent>
                </Card>
              </div>

              <Card>
                <CardHeader>
                  <CardTitle className="flex items-center gap-2">
                    <Building2 className="h-5 w-5" />
                    Accounts
                  </CardTitle>
                  <CardDescription>Client's bank accounts</CardDescription>
                </CardHeader>
                <CardContent>
                  <AccountList key={refreshKey} clientId={id} />
                </CardContent>
              </Card>
            </div>
          </main>
      </div>

      <CreateAccountDialog
        open={showAccountDialog}
        onOpenChange={setShowAccountDialog}
        clientId={id}
        onSuccess={() => setRefreshKey((prev) => prev + 1)}
      />
    </div>
    </RoleGuard>
  )
}
