"use client"

import { useEffect, useState } from "react"
import { Header } from "@/components/layout/header"
import { Sidebar } from "@/components/layout/sidebar"
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card"
import { Users, Building2, Activity } from "lucide-react"
import { ActivityLog } from "@/components/agent/activity-log"
import { getUser } from "@/lib/auth"
import { RoleGuard } from "@/components/auth/role-guard"
import { apiClient } from "@/lib/api-client"

interface DashboardStats {
  totalClients: number
  totalAccounts: number
  pendingVerifications: number
  recentActivities: number
}

export default function AgentDashboard() {
  const [stats, setStats] = useState<DashboardStats>({
    totalClients: 0,
    totalAccounts: 0,
    pendingVerifications: 0,
    recentActivities: 0,
  })

  useEffect(() => {
    // Placeholder stats until API is implemented
    setStats({
      totalClients: 10,
      totalAccounts: 5,
      pendingVerifications: 2,
      recentActivities: 15,
    })
    // fetchStats()
  }, [])

  const fetchStats = async () => {
    try {
      const user = getUser()
      const response = await apiClient.get<DashboardStats>(`/api/agent/stats?agentId=${user?.id}`)
      if (response.data) {
        setStats(response.data)
      }
    } catch (error) {
      console.error("Failed to fetch stats:", error)
    }
  }

  return (
    <RoleGuard requiredRole="agent">
      <div className="min-h-screen bg-background">
        <Header />
        <div className="flex">
          <Sidebar />
          <main className="flex-1 p-6">
            <div className="max-w-7xl mx-auto space-y-6">
              <div className="flex items-center justify-between">
                <div>
                  <h1 className="text-3xl font-bold">Agent Dashboard</h1>
                  <p className="text-muted-foreground">Manage your clients and accounts</p>
                </div>
              </div>

              {/* Stats Cards */}
              <div className="grid gap-4 md:grid-cols-2 lg:grid-cols-4">
                <Card>
                  <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
                    <CardTitle className="text-sm font-medium">My Clients</CardTitle>
                    <Users className="h-4 w-4 text-muted-foreground" />
                  </CardHeader>
                  <CardContent>
                    <div className="text-2xl font-bold">{stats.totalClients}</div>
                    <p className="text-xs text-muted-foreground">Total clients managed</p>
                  </CardContent>
                </Card>

                <Card>
                  <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
                    <CardTitle className="text-sm font-medium">Accounts</CardTitle>
                    <Building2 className="h-4 w-4 text-muted-foreground" />
                  </CardHeader>
                  <CardContent>
                    <div className="text-2xl font-bold">{stats.totalAccounts}</div>
                    <p className="text-xs text-muted-foreground">Active accounts</p>
                  </CardContent>
                </Card>

                <Card>
                  <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
                    <CardTitle className="text-sm font-medium">Pending Verifications</CardTitle>
                    <Activity className="h-4 w-4 text-muted-foreground" />
                  </CardHeader>
                  <CardContent>
                    <div className="text-2xl font-bold">{stats.pendingVerifications}</div>
                    <p className="text-xs text-muted-foreground">Awaiting verification</p>
                  </CardContent>
                </Card>

                <Card>
                  <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
                    <CardTitle className="text-sm font-medium">Recent Activities</CardTitle>
                    <Activity className="h-4 w-4 text-muted-foreground" />
                  </CardHeader>
                  <CardContent>
                    <div className="text-2xl font-bold">{stats.recentActivities}</div>
                    <p className="text-xs text-muted-foreground">Last 7 days</p>
                  </CardContent>
                </Card>
              </div>

              <ActivityLog />
            </div>
          </main>
        </div>
      </div>
    </RoleGuard>
  )
}
