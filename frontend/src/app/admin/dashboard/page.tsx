"use client"

import { ActivityLog } from "@/components/admin/activity-log"
import { RoleGuard } from "@/components/auth/role-guard"
import { Header } from "@/components/layout/header"
import { Sidebar } from "@/components/layout/sidebar"
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card"
import { activityService } from "@/lib/activity-service"
import { fetchAllAgents } from "@/lib/users-service"
import { Activity, UserCheck, Users } from "lucide-react"
import { useEffect, useState } from "react"

interface DashboardStats {
  totalAgents: number
  activeAgents: number
  recentActivities: number
  totalActions: number
}

export default function AdminDashboard() {
  const [stats, setStats] = useState<DashboardStats>({
    totalAgents: 0,
    activeAgents: 0,
    recentActivities: 0,
    totalActions: 0,
  })
  const [loading, setLoading] = useState(true)
  const [sidebarOpen, setSidebarOpen] = useState(false)

  useEffect(() => {
    fetchStats()
  }, [])

  const fetchStats = async () => {
    try {
      setLoading(true)

      // Fetch all required data in parallel for better performance
      const [agents, allActivities] = await Promise.all([
        fetchAllAgents().catch(err => {
          console.warn("Failed to fetch agents:", err)
          return []
        }),
        activityService.getAllActivities(100).catch(err => {
          console.warn("Failed to fetch activities:", err)
          return { activities: [], count: 0 }
        })
      ])

      // Ensure activities array exists
      const activities = allActivities?.activities || []

      // Calculate stats from activities
      const now = Date.now()
      const oneDayAgo = now - (24 * 60 * 60 * 1000)
      const sevenDaysAgo = now - (7 * 24 * 60 * 60 * 1000)

      // Get agents active in last 7 days from activities
      const activeAgentIds = new Set(
        activities
          .filter(activity => {
            const activityTime = activity.timestamp * 1000
            return activityTime >= sevenDaysAgo
          })
          .map(activity => activity.user_id)
      )

      // Count recent activities (last 24 hours)
      const recentActivitiesCount = activities.filter(activity => {
        const activityTime = activity.timestamp * 1000
        return activityTime >= oneDayAgo
      }).length

      setStats({
        totalAgents: agents.length,
        activeAgents: activeAgentIds.size,
        recentActivities: recentActivitiesCount,
        totalActions: allActivities?.count || 0,
      })
    } catch (error) {
      console.error("Failed to fetch stats:", error)
      // Set default values on error
      setStats({
        totalAgents: 0,
        activeAgents: 0,
        recentActivities: 0,
        totalActions: 0,
      })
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
          <main className="flex-1 p-3 sm:p-6">
            <div className="max-w-7xl mx-auto space-y-6">
              <div className="flex items-center justify-between">
                <div>
                  <h1 className="text-3xl font-bold">Admin Dashboard</h1>
                  <p className="text-muted-foreground">Manage users and monitor system activities</p>
                </div>
              </div>

              {/* Stats Cards */}
              <div className="grid gap-4 md:grid-cols-2 lg:grid-cols-4">
                <Card>
                  <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
                    <CardTitle className="text-sm font-medium">Total Agents</CardTitle>
                    <Users className="h-4 w-4 text-muted-foreground" />
                  </CardHeader>
                  <CardContent>
                    {loading ? (
                      <div className="text-2xl font-bold text-muted-foreground">--</div>
                    ) : (
                      <div className="text-2xl font-bold">{stats.totalAgents}</div>
                    )}
                    <p className="text-xs text-muted-foreground">Registered agents</p>
                  </CardContent>
                </Card>

                <Card>
                  <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
                    <CardTitle className="text-sm font-medium">Active Agents</CardTitle>
                    <UserCheck className="h-4 w-4 text-muted-foreground" />
                  </CardHeader>
                  <CardContent>
                    {loading ? (
                      <div className="text-2xl font-bold text-muted-foreground">--</div>
                    ) : (
                      <div className="text-2xl font-bold">{stats.activeAgents}</div>
                    )}
                    <p className="text-xs text-muted-foreground">Active last 7 days</p>
                  </CardContent>
                </Card>

                <Card>
                  <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
                    <CardTitle className="text-sm font-medium">Total Actions</CardTitle>
                    <Activity className="h-4 w-4 text-muted-foreground" />
                  </CardHeader>
                  <CardContent>
                    {loading ? (
                      <div className="text-2xl font-bold text-muted-foreground">--</div>
                    ) : (
                      <div className="text-2xl font-bold">{stats.totalActions}</div>
                    )}
                    <p className="text-xs text-muted-foreground">All-time agent actions</p>
                  </CardContent>
                </Card>

                <Card>
                  <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
                    <CardTitle className="text-sm font-medium">Recent Activity</CardTitle>
                    <Activity className="h-4 w-4 text-muted-foreground" />
                  </CardHeader>
                  <CardContent>
                    {loading ? (
                      <div className="text-2xl font-bold text-muted-foreground">--</div>
                    ) : (
                      <div className="text-2xl font-bold">{stats.recentActivities}</div>
                    )}
                    <p className="text-xs text-muted-foreground">Last 24 hours</p>
                  </CardContent>
                </Card>
              </div>

              {/* Activity Log */}
              <ActivityLog />
            </div>
          </main>
        </div>
      </div>
    </RoleGuard>
  )
}