"use client"

import { AccountList } from "@/components/agent/account-list"
import { CreateAccountDialog } from "@/components/agent/create-account-dialog"
import { RoleGuard } from "@/components/auth/role-guard"
import { Header } from "@/components/layout/header"
import { Sidebar } from "@/components/layout/sidebar"
import { Badge } from "@/components/ui/badge"
import { Button } from "@/components/ui/button"
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card"
import { useToast } from "@/hooks/use-toast"
import { getUser } from "@/lib/auth"
import { apiClient } from "@/lib/api-client"
import { ArrowLeft, Building2, CheckCircle, Loader2, Mail, MapPin, Pencil, Phone, Plus, User, XCircle } from "lucide-react"
import { useRouter, useSearchParams } from "next/navigation"
import { Suspense, useEffect, useState } from "react"

interface Client {
    id: string
    agentId: string
    firstName: string
    lastName: string
    dateOfBirth: string
    gender: string
    email: string
    phone: string
    address: string
    city: string
    state: string
    country: string
    postalCode: string
    verificationStatus: "Pending" | "Verified" | "Rejected"
    accountCount?: number
}

// Dummy client data removed - now using real backend API

function ClientDetailContent() {
    const searchParams = useSearchParams()
    const id = searchParams.get('id')
    const router = useRouter()
    const { toast } = useToast()
    const [client, setClient] = useState<Client | null>(null)
    const [loading, setLoading] = useState(true)
    const [showAccountDialog, setShowAccountDialog] = useState(false)
    const [refreshKey, setRefreshKey] = useState(0)
    const [sidebarOpen, setSidebarOpen] = useState(false)

    useEffect(() => {
        if (!id) {
            toast({
                title: "Error",
                description: "No client ID provided",
                variant: "destructive",
            })
            setTimeout(() => {
                router.push("/agent/clients")
            }, 2000)
            return
        }

        fetchClient()
    }, [id, refreshKey])

    // Helper function to map backend response to frontend interface
    const mapBackendClientToFrontend = (backendClient: any): Client => {
        return {
            id: backendClient.client_id,
            agentId: backendClient.agent_id,
            firstName: backendClient.first_name,
            lastName: backendClient.last_name,
            dateOfBirth: backendClient.date_of_birth,
            gender: backendClient.gender,
            email: backendClient.email,
            phone: backendClient.phone,
            address: backendClient.address,
            city: backendClient.city,
            state: backendClient.state,
            country: backendClient.country,
            postalCode: backendClient.postal_code,
            verificationStatus: backendClient.verification_status,
            accountCount: backendClient.account_count || 0,
        }
    }

    const fetchClient = async () => {
        if (!id) return

        try {
            setLoading(true)
            const response = await apiClient.get(`/api/clients/${id}`)
            
            if (response.error) {
                if (response.error.includes('404') || response.error.includes('not found')) {
                    throw new Error("Client not found")
                } else if (response.error.includes('403') || response.error.includes('unauthorized')) {
                    throw new Error("You are not authorized to view this client")
                }
                throw new Error(response.error)
            }

            if (!response.data) {
                throw new Error("Client not found")
            }

            // Map backend response to frontend interface
            const mappedClient = mapBackendClientToFrontend(response.data)
            setClient(mappedClient)
        } catch (error: any) {
            let errorMessage = "Failed to load client details. Please try again."

            if (error?.message?.includes("not found")) {
                errorMessage = "Client not found."
            } else if (error?.message?.includes("unauthorized") || error?.message?.includes("authorized")) {
                errorMessage = "You are not authorized to view this client."
            } else if (error?.message) {
                errorMessage = error.message
            }

            toast({
                title: "Error",
                description: errorMessage,
                variant: "destructive",
            })

            setTimeout(() => {
                router.push("/agent/clients")
            }, 2000)
        } finally {
            setLoading(false)
        }
    }

    const handleUpdateVerificationStatus = async (status: "Verified" | "Rejected") => {
        if (!id || !client) return

        try {
            const response = await apiClient.post(`/api/clients/${id}/verify`, { status })
            
            if (response.error) {
                throw new Error(response.error)
            }

            toast({
                title: "Success",
                description: `Client ${status.toLowerCase()} successfully.`,
            })

            // Refresh client data from backend
            await fetchClient()
        } catch (error: any) {
            console.error(`Failed to ${status.toLowerCase()} client:`, error)
            const errorMessage = error?.message || `Failed to ${status.toLowerCase()} client. Please try again.`
            toast({
                title: "Error",
                description: errorMessage,
                variant: "destructive",
            })
        }
    }

    if (loading) {
        return (
            <div className="min-h-screen bg-background">
                <Header onMenuToggle={() => setSidebarOpen(!sidebarOpen)} isMenuOpen={sidebarOpen} />
                <div className="flex">
                    <Sidebar isOpen={sidebarOpen} onClose={() => setSidebarOpen(false)} />
                    <main className="flex-1 p-3 sm:p-6">
                        <div className="flex items-center justify-center min-h-[400px]">
                            <Loader2 className="h-8 w-8 animate-spin text-muted-foreground" />
                        </div>
                    </main>
                </div>
            </div>
        )
    }

    if (!client) {
        return (
            <div className="min-h-screen bg-background">
                <Header onMenuToggle={() => setSidebarOpen(!sidebarOpen)} isMenuOpen={sidebarOpen} />
                <div className="flex">
                    <Sidebar isOpen={sidebarOpen} onClose={() => setSidebarOpen(false)} />
                    <main className="flex-1 p-3 sm:p-6">
                        <div className="flex flex-col items-center justify-center min-h-[400px]">
                            <div className="text-center space-y-4">
                                <div className="text-6xl mb-4">⚠️</div>
                                <h2 className="text-2xl font-bold">Client Not Found</h2>
                                <p className="text-muted-foreground max-w-md">
                                    The client you&apos;re trying to view doesn&apos;t exist or you don&apos;t have permission to view it.
                                </p>
                                <div className="pt-4">
                                    <Button onClick={() => router.push("/agent/clients")} className="cursor-pointer">
                                        Back to Clients
                                    </Button>
                                </div>
                            </div>
                        </div>
                    </main>
                </div>
            </div>
        )
    }

    const getVerificationBadgeVariant = (status: string) => {
        switch (status) {
            case "Verified":
                return "default"
            case "Pending":
                return "secondary"
            case "Rejected":
                return "destructive"
            default:
                return "secondary"
        }
    }

    return (
        <div className="min-h-screen bg-background">
            <Header onMenuToggle={() => setSidebarOpen(!sidebarOpen)} isMenuOpen={sidebarOpen} />
            <div className="flex">
                <Sidebar isOpen={sidebarOpen} onClose={() => setSidebarOpen(false)} />
                <main className="flex-1 p-3 sm:p-6">
                    <div className="max-w-7xl mx-auto space-y-6">
                        {/* Back Button and Client Name together */}
                        <div className="flex flex-col sm:flex-row sm:items-start sm:justify-between gap-4">
                            <div className="flex items-center gap-4 flex-1 min-w-0">
                                <Button variant="ghost" size="sm" className="cursor-pointer flex-shrink-0" onClick={() => router.push("/agent/clients")}>
                                    <ArrowLeft className="h-4 w-4 mr-2" />
                                    Back to Clients
                                </Button>
                                <div className="flex-1 min-w-0">
                                    <h1 className="text-2xl sm:text-3xl font-bold truncate">
                                        {client.firstName} {client.lastName}
                                    </h1>
                                    <p className="text-muted-foreground mt-1">Client Details</p>
                                </div>
                            </div>

                            {/* Action Buttons - Stack vertically on mobile, horizontally on desktop */}
                            <div className="flex flex-col sm:flex-row gap-2 w-full sm:w-auto">
                                <Button
                                    variant="outline"
                                    className="cursor-pointer w-full sm:w-auto"
                                    onClick={() => router.push(`/agent/clients/edit?id=${id}`)}
                                >
                                    <Pencil className="h-4 w-4 mr-2" />
                                    Edit Profile
                                </Button>
                                {client.verificationStatus !== "Verified" && (
                                    <>
                                        <Button 
                                            onClick={() => handleUpdateVerificationStatus("Verified")} 
                                            className="cursor-pointer w-full sm:w-auto"
                                        >
                                            <CheckCircle className="h-4 w-4 mr-2" />
                                            Verify Client
                                        </Button>
                                        {client.verificationStatus === "Pending" && (
                                            <Button 
                                                variant="destructive"
                                                onClick={() => handleUpdateVerificationStatus("Rejected")} 
                                                className="cursor-pointer w-full sm:w-auto"
                                            >
                                                <XCircle className="h-4 w-4 mr-2" />
                                                Reject Client
                                            </Button>
                                        )}
                                    </>
                                )}
                                <Button 
                                    variant="outline" 
                                    className="cursor-pointer w-full sm:w-auto" 
                                    onClick={() => setShowAccountDialog(true)}
                                >
                                    <Plus className="h-4 w-4 mr-2" />
                                    Add Account
                                </Button>
                            </div>
                        </div>

                        <div className="grid gap-6 md:grid-cols-2">
                            <Card>
                                <CardHeader>
                                    <CardTitle className="flex items-center gap-2">
                                        <User className="h-5 w-5" />
                                        Personal Information
                                    </CardTitle>
                                    <CardDescription>Client&apos;s personal details</CardDescription>
                                </CardHeader>
                                <CardContent className="space-y-4">
                                    <div className="grid grid-cols-2 gap-4">
                                        <div>
                                            <p className="text-sm text-muted-foreground">Client ID</p>
                                            <p className="font-medium font-mono">{client.id}</p>
                                        </div>
                                        <div>
                                            <p className="text-sm text-muted-foreground">Verification Status</p>
                                            <Badge variant={getVerificationBadgeVariant(client.verificationStatus)}>
                                                {client.verificationStatus}
                                            </Badge>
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
                                        <div className="flex-1">
                                            <p className="text-sm text-muted-foreground">Email</p>
                                            <p className="font-medium break-all">{client.email}</p>
                                        </div>
                                    </div>
                                    <div className="flex items-start gap-3">
                                        <Phone className="h-4 w-4 text-muted-foreground mt-1" />
                                        <div className="flex-1">
                                            <p className="text-sm text-muted-foreground">Phone Number</p>
                                            <p className="font-medium">{client.phone}</p>
                                        </div>
                                    </div>
                                    <div className="flex items-start gap-3">
                                        <MapPin className="h-4 w-4 text-muted-foreground mt-1" />
                                        <div className="flex-1">
                                            <p className="text-sm text-muted-foreground">Address</p>
                                            <p className="font-medium">
                                                {client.address}
                                            </p>
                                            <p className="font-medium">
                                                {client.city}, {client.state} {client.postalCode}
                                            </p>
                                            <p className="font-medium">
                                                {client.country}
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
                                <CardDescription>Client&apos;s bank accounts and transactions</CardDescription>
                            </CardHeader>
                            <CardContent>
                                <AccountList key={refreshKey} clientId={id!} />
                            </CardContent>
                        </Card>
                    </div>
                </main>
            </div>

            <CreateAccountDialog
                open={showAccountDialog}
                onOpenChange={setShowAccountDialog}
                clientId={id!}
                onSuccess={() => setRefreshKey((prev) => prev + 1)}
            />
        </div>
    )
}

export default function ClientDetailPage() {
    return (
        <RoleGuard requiredRole="agent">
            <Suspense fallback={
                <div className="min-h-screen bg-background">
                    <Header />
                    <div className="flex">
                        <Sidebar />
                        <main className="flex-1 p-6">
                            <div className="flex items-center justify-center min-h-[400px]">
                                <Loader2 className="h-8 w-8 animate-spin text-muted-foreground" />
                            </div>
                        </main>
                    </div>
                </div>
            }>
                <ClientDetailContent />
            </Suspense>
        </RoleGuard>
    )
}
