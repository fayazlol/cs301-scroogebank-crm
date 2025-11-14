"use client"

import { ActivityLog } from "@/components/agent/activity-log"
import { RoleGuard } from "@/components/auth/role-guard"
import { Header } from "@/components/layout/header"
import { Sidebar } from "@/components/layout/sidebar"
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card"
import { fetchAccountsForAgent } from "@/lib/accounts-service"
import { ActivityResponse, activityService } from "@/lib/activity-service"
import { getUser } from "@/lib/auth"
import { fetchClientsForAgent } from "@/lib/clients-service"
import { Activity, AlertCircle, Building2, Users } from "lucide-react"
import { useEffect, useState } from "react"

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
  const [loading, setLoading] = useState(true)
  const [sidebarOpen, setSidebarOpen] = useState(false)

  useEffect(() => {
    fetchStats()
  }, [])

  const fetchStats = async () => {
    try {
      setLoading(true)
      const user = getUser()
      if (!user) return

      // Fetch clients for this agent
      const clients = await fetchClientsForAgent()

      // Fetch accounts for this agent
      const accounts = await fetchAccountsForAgent()

      // Try to fetch recent activities - might fail if API not deployed yet
      let activities: ActivityResponse = { activities: [], count: 0 }
      try {
        activities = await activityService.getActivitiesForUser(user.id, 100)
      } catch (activityError) {
        console.warn("Failed to fetch activities, using fallback values:", activityError)
      }

      // Calculate stats
      const now = Date.now()
      const sevenDaysAgo = now - (7 * 24 * 60 * 60 * 1000)
      const recentActivitiesCount = activities.activities.filter(activity => {
        const activityTime = activity.timestamp * 1000 // Convert to milliseconds
        return activityTime >= sevenDaysAgo
      }).length

      setStats({
        totalClients: clients.length,
        totalAccounts: accounts.length,
        pendingVerifications: clients.filter(c => c.verificationStatus === 'Pending').length,
        recentActivities: recentActivitiesCount,
      })
    } catch (error) {
      console.error("Failed to fetch stats:", error)
    } finally {
      setLoading(false)
    }
  }

  return (
    <RoleGuard requiredRole="agent">
      <div className="min-h-screen bg-background">
        <Header onMenuToggle={() => setSidebarOpen(!sidebarOpen)} isMenuOpen={sidebarOpen} />
        <div className="flex">
          <Sidebar isOpen={sidebarOpen} onClose={() => setSidebarOpen(false)} />
          <main className="flex-1 p-3 sm:p-6">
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
                    {loading ? (
                      <div className="text-2xl font-bold text-muted-foreground">--</div>
                    ) : (
                      <div className="text-2xl font-bold">{stats.totalClients}</div>
                    )}
                    <p className="text-xs text-muted-foreground">Total clients managed</p>
                  </CardContent>
                </Card>

                <Card>
                  <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
                    <CardTitle className="text-sm font-medium">Accounts</CardTitle>
                    <Building2 className="h-4 w-4 text-muted-foreground" />
                  </CardHeader>
                  <CardContent>
                    {loading ? (
                      <div className="text-2xl font-bold text-muted-foreground">--</div>
                    ) : (
                      <div className="text-2xl font-bold">{stats.totalAccounts}</div>
                    )}
                    <p className="text-xs text-muted-foreground">Active accounts</p>
                  </CardContent>
                </Card>

                <Card>
                  <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
                    <CardTitle className="text-sm font-medium">Pending Verifications</CardTitle>
                    <AlertCircle className="h-4 w-4 text-muted-foreground" />
                  </CardHeader>
                  <CardContent>
                    {loading ? (
                      <div className="text-2xl font-bold text-muted-foreground">--</div>
                    ) : (
                      <div className="text-2xl font-bold">{stats.pendingVerifications}</div>
                    )}
                    <p className="text-xs text-muted-foreground">Awaiting verification</p>
                  </CardContent>
                </Card>

                <Card>
                  <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
                    <CardTitle className="text-sm font-medium">Recent Activities</CardTitle>
                    <Activity className="h-4 w-4 text-muted-foreground" />
                  </CardHeader>
                  <CardContent>
                    {loading ? (
                      <div className="text-2xl font-bold text-muted-foreground">--</div>
                    ) : (
                      <div className="text-2xl font-bold">{stats.recentActivities}</div>
                    )}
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
