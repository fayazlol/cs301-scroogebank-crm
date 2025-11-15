"use client"

import { TransactionList } from "@/components/agent/transaction-list"
import { RoleGuard } from "@/components/auth/role-guard"
import { Header } from "@/components/layout/header"
import { Sidebar } from "@/components/layout/sidebar"
import { Badge } from "@/components/ui/badge"
import { Button } from "@/components/ui/button"
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card"
import { useToast } from "@/hooks/use-toast"
import { getUser } from "@/lib/auth"
import { ArrowLeft, Building2, Calendar, DollarSign, MapPin } from "lucide-react"
import { useRouter, useSearchParams } from "next/navigation"
import { Suspense, useEffect, useState } from "react"

interface Account {
    id: string
    clientId: string
    agentId: string
    accountType: string
    accountStatus: string
    openingDate: string
    initialDeposit: number
    currency: string
    branchId: string
    balance?: number
}

// Dummy account data for testing
const DUMMY_ACCOUNTS: Account[] = [
    {
        id: "A001",
        clientId: "C001",
        agentId: "agent-001",
        accountType: "Savings",
        accountStatus: "Active",
        openingDate: "2024-01-15",
        initialDeposit: 5000,
        currency: "SGD",
        branchId: "BR001",
        balance: 12500,
    },
    {
        id: "A002",
        clientId: "C001",
        agentId: "agent-001",
        accountType: "Current",
        accountStatus: "Active",
        openingDate: "2024-02-20",
        initialDeposit: 10000,
        currency: "SGD",
        branchId: "BR001",
        balance: 8750,
    },
    {
        id: "A003",
        clientId: "C002",
        agentId: "agent-001",
        accountType: "Savings",
        accountStatus: "Active",
        openingDate: "2024-03-10",
        initialDeposit: 3000,
        currency: "SGD",
        branchId: "BR002",
        balance: 3250,
    },
    {
        id: "A004",
        clientId: "C003",
        agentId: "agent-002",
        accountType: "Savings",
        accountStatus: "Active",
        openingDate: "2024-04-05",
        initialDeposit: 7500,
        currency: "SGD",
        branchId: "BR001",
        balance: 9200,
    },
]

function AccountDetailContent() {
    const searchParams = useSearchParams()
    const router = useRouter()
    const { toast } = useToast()
    const accountId = searchParams.get("accountId")
    const clientId = searchParams.get("clientId")

    const [account, setAccount] = useState<Account | null>(null)
    const [loading, setLoading] = useState(true)
    const [refreshKey, setRefreshKey] = useState(0)
    const [sidebarOpen, setSidebarOpen] = useState(false)

    useEffect(() => {
        if (!accountId) {
            toast({
                title: "Error",
                description: "No account ID provided",
                variant: "destructive",
            })
            setTimeout(() => {
                router.push("/agent/clients")
            }, 2000)
            return
        }

        fetchAccount()
    }, [accountId, refreshKey])

    const fetchAccount = async () => {
        if (!accountId) return

        try {
            setLoading(true)
            const user = getUser()
            const currentAgentId = "agent-001" //user?.id || "agent-001" // Default for testing

            // Use dummy data for now (remove this when API is ready)
            const dummyAccount = DUMMY_ACCOUNTS.find(a => a.id === accountId)

            if (dummyAccount) {
                // Authorization check: Agent can only view accounts of their own clients
                if (dummyAccount.agentId !== currentAgentId) {
                    toast({
                        title: "Unauthorized",
                        description: "You are not authorized to view this account.",
                        variant: "destructive",
                    })
                    setTimeout(() => {
                        router.push("/agent/clients")
                    }, 2000)
                    return
                }

                setAccount(dummyAccount)
            } else {
                // When using dummy data, throw error if account not found
                throw new Error("Account not found in dummy data")

                // Uncomment this when API is ready:
                // const accountServiceUrl = process.env.NEXT_PUBLIC_ACCOUNT_SERVICE_URL
                // const response = await fetch(`${accountServiceUrl}/accounts/${accountId}`, {
                //   credentials: 'include',
                // })
                // if (!response.ok) {
                //   throw new Error("Account not found")
                // }
                // const data = await response.json()
                // setAccount(data)
            }
        } catch (error: any) {
            console.error("Failed to fetch account:", error)

            let errorMessage = "Failed to load account details. Please try again."
            if (error?.response?.status === 403) {
                errorMessage = "You are not authorized to view this account."
            } else if (error?.response?.status === 404) {
                errorMessage = "Account not found."
            }

            toast({
                title: "Error",
                description: errorMessage,
                variant: "destructive",
            })

            setTimeout(() => {
                if (clientId) {
                    router.push(`/agent/clients/view?id=${clientId}`)
                } else {
                    router.push("/agent/clients")
                }
            }, 2000)
        } finally {
            setLoading(false)
        }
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

    const handleBack = () => {
        if (clientId) {
            router.push(`/agent/clients/view?id=${clientId}`)
        } else {
            router.push("/agent/clients")
        }
    }

    if (loading) {
        return (
            <div className="min-h-screen bg-background">
                <Header onMenuToggle={() => setSidebarOpen(!sidebarOpen)} isMenuOpen={sidebarOpen} />
                <div className="flex">
                    <Sidebar isOpen={sidebarOpen} onClose={() => setSidebarOpen(false)} />
                    <main className="flex-1 p-3 sm:p-6">
                        <div className="text-center text-muted-foreground">Loading account details...</div>
                    </main>
                </div>
            </div>
        )
    }

    if (!account || !accountId) {
        return (
            <div className="min-h-screen bg-background">
                <Header onMenuToggle={() => setSidebarOpen(!sidebarOpen)} isMenuOpen={sidebarOpen} />
                <div className="flex">
                    <Sidebar isOpen={sidebarOpen} onClose={() => setSidebarOpen(false)} />
                    <main className="flex-1 p-3 sm:p-6">
                        <div className="text-center text-muted-foreground">Account not found</div>
                    </main>
                </div>
            </div>
        )
    }

    return (
        <div className="min-h-screen bg-background">
            <Header onMenuToggle={() => setSidebarOpen(!sidebarOpen)} isMenuOpen={sidebarOpen} />
            <div className="flex">
                <Sidebar isOpen={sidebarOpen} onClose={() => setSidebarOpen(false)} />
                <main className="flex-1 p-3 sm:p-6">
                    <div className="max-w-7xl mx-auto space-y-6">
                        <div className="flex items-start justify-between">
                            <div className="flex items-center gap-4">
                                <Button
                                    variant="ghost"
                                    size="sm"
                                    className="cursor-pointer"
                                    onClick={handleBack}
                                >
                                    <ArrowLeft className="h-4 w-4 mr-2" />
                                    Back
                                </Button>
                                <div>
                                    <h1 className="text-3xl font-bold">Account Details</h1>
                                    <p className="text-muted-foreground mt-1 font-mono">{account.id}</p>
                                </div>
                            </div>
                        </div>

                        <div className="grid gap-6 md:grid-cols-3">
                            <Card>
                                <CardHeader>
                                    <CardTitle className="flex items-center gap-2 text-lg">
                                        <Building2 className="h-5 w-5" />
                                        Account Type
                                    </CardTitle>
                                </CardHeader>
                                <CardContent>
                                    <p className="text-2xl font-bold">{account.accountType}</p>
                                    <Badge variant={getStatusVariant(account.accountStatus)} className="mt-2">
                                        {account.accountStatus}
                                    </Badge>
                                </CardContent>
                            </Card>

                            <Card>
                                <CardHeader>
                                    <CardTitle className="flex items-center gap-2 text-lg">
                                        <DollarSign className="h-5 w-5" />
                                        Balance
                                    </CardTitle>
                                </CardHeader>
                                <CardContent>
                                    <p className="text-2xl font-bold">
                                        {account.currency} {(account.balance || account.initialDeposit).toLocaleString()}
                                    </p>
                                    <p className="text-sm text-muted-foreground mt-2">
                                        Initial: {account.currency} {account.initialDeposit.toLocaleString()}
                                    </p>
                                </CardContent>
                            </Card>

                            <Card>
                                <CardHeader>
                                    <CardTitle className="flex items-center gap-2 text-lg">
                                        <Calendar className="h-5 w-5" />
                                        Opening Date
                                    </CardTitle>
                                </CardHeader>
                                <CardContent>
                                    <p className="text-2xl font-bold">
                                        {new Date(account.openingDate).toLocaleDateString()}
                                    </p>
                                    <p className="text-sm text-muted-foreground mt-2 flex items-center gap-1">
                                        <MapPin className="h-3 w-3" />
                                        Branch: {account.branchId}
                                    </p>
                                </CardContent>
                            </Card>
                        </div>

                        <Card>
                            <CardHeader>
                                <CardTitle>Account Information</CardTitle>
                                <CardDescription>Detailed account information</CardDescription>
                            </CardHeader>
                            <CardContent>
                                <div className="grid gap-4 md:grid-cols-2">
                                    <div>
                                        <p className="text-sm text-muted-foreground">Account ID</p>
                                        <p className="font-medium font-mono">{account.id}</p>
                                    </div>
                                    <div>
                                        <p className="text-sm text-muted-foreground">Client ID</p>
                                        <p className="font-medium font-mono">{account.clientId}</p>
                                    </div>
                                    <div>
                                        <p className="text-sm text-muted-foreground">Account Type</p>
                                        <p className="font-medium">{account.accountType}</p>
                                    </div>
                                    <div>
                                        <p className="text-sm text-muted-foreground">Status</p>
                                        <Badge variant={getStatusVariant(account.accountStatus)}>
                                            {account.accountStatus}
                                        </Badge>
                                    </div>
                                    <div>
                                        <p className="text-sm text-muted-foreground">Currency</p>
                                        <p className="font-medium">{account.currency}</p>
                                    </div>
                                    <div>
                                        <p className="text-sm text-muted-foreground">Branch ID</p>
                                        <p className="font-medium">{account.branchId}</p>
                                    </div>
                                </div>
                            </CardContent>
                        </Card>

                        <Card className="pb-64">
                            <CardHeader>
                                <CardTitle>Transaction History</CardTitle>
                                <CardDescription>Detailed transaction records</CardDescription>
                            </CardHeader>
                            <CardContent>
                                <TransactionList key={refreshKey} accountId={accountId} />
                            </CardContent>
                        </Card>
                    </div>
                </main>
            </div>
        </div>
    )
}

export default function AccountDetailPage() {
    return (
        <RoleGuard requiredRole="agent">
            <Suspense fallback={
                <div className="min-h-screen bg-background">
                    <Header />
                    <div className="flex">
                        <Sidebar />
                        <main className="flex-1 p-6">
                            <div className="text-center text-muted-foreground">Loading...</div>
                        </main>
                    </div>
                </div>
            }>
                <AccountDetailContent />
            </Suspense>
        </RoleGuard>
    )
}
