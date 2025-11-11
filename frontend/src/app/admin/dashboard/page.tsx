"use client"

import { useEffect, useState } from "react"
import { Header } from "@/components/layout/header"
import { Sidebar } from "@/components/layout/sidebar"
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card"
import { Users, Activity } from "lucide-react"
import { ActivityLog } from "@/components/admin/activity-log"
import { RoleGuard } from "@/components/auth/role-guard"
import { apiClient } from "@/lib/api-client"

interface DashboardStats {
  totalUsers: number
  totalAgents: number
  totalAdmins: number
  recentActivities: number
}

export default function AdminDashboard() {
  const [stats, setStats] = useState<DashboardStats>({
    totalUsers: 0,
    totalAgents: 0,
    totalAdmins: 0,
    recentActivities: 0,
  })

  useEffect(() => {
    // Placeholder stats until API is implemented
    setStats({
      totalUsers: 10,
      totalAgents: 5,
      totalAdmins: 2,
      recentActivities: 15,
    })
    // fetchStats()
  }, [])

  const fetchStats = async () => {
    try {
      const response = await apiClient.get<DashboardStats>("/api/admin/stats")
      if (response.data) {
        setStats(response.data)
      }
    } catch (error) {
      console.error("Failed to fetch stats:", error)
    }
  }

  return (
    <RoleGuard requiredRole="admin">
      <div className="min-h-screen bg-background">
        <Header />
        <div className="flex">
          <Sidebar />
          <main className="flex-1 p-6">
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
                    <CardTitle className="text-sm font-medium">Total Users</CardTitle>
                    <Users className="h-4 w-4 text-muted-foreground" />
                  </CardHeader>
                  <CardContent>
                    <div className="text-2xl font-bold">{stats.totalUsers}</div>
                    <p className="text-xs text-muted-foreground">Active system users</p>
                  </CardContent>
                </Card>

                <Card>
                  <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
                    <CardTitle className="text-sm font-medium">Agents</CardTitle>
                    <Users className="h-4 w-4 text-muted-foreground" />
                  </CardHeader>
                  <CardContent>
                    <div className="text-2xl font-bold">{stats.totalAgents}</div>
                    <p className="text-xs text-muted-foreground">Active agents</p>
                  </CardContent>
                </Card>

                <Card>
                  <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
                    <CardTitle className="text-sm font-medium">Administrators</CardTitle>
                    <Users className="h-4 w-4 text-muted-foreground" />
                  </CardHeader>
                  <CardContent>
                    <div className="text-2xl font-bold">{stats.totalAdmins}</div>
                    <p className="text-xs text-muted-foreground">System administrators</p>
                  </CardContent>
                </Card>

                <Card>
                  <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
                    <CardTitle className="text-sm font-medium">Recent Activities</CardTitle>
                    <Activity className="h-4 w-4 text-muted-foreground" />
                  </CardHeader>
                  <CardContent>
                    <div className="text-2xl font-bold">{stats.recentActivities}</div>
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
