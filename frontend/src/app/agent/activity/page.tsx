"use client"

import { useEffect, useState } from "react"
import { Header } from "@/components/layout/header"
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card"
import { Badge } from "@/components/ui/badge"
import { ScrollArea } from "@/components/ui/scroll-area"
import { Sidebar } from "@/components/layout/sidebar"
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from "@/components/ui/select"
import { formatDistanceToNow } from "date-fns"
import { getUser } from "@/lib/auth"
import { Activity } from "lucide-react"
import { RoleGuard } from "@/components/auth/role-guard"

interface ActivityLog {
  id: string
  agentId: string
  agentName: string
  clientId: string
  action: "Create" | "Read" | "Update" | "Delete"
  attribute: string
  beforeValue: string
  afterValue: string
  dateTime: string
}

export default function ActivityPage() {
  const [activities, setActivities] = useState<ActivityLog[]>([])
  const [loading, setLoading] = useState(true)
  const [filter, setFilter] = useState<string>("all")
  const [sidebarOpen, setSidebarOpen] = useState(false)

  useEffect(() => {
    // fetchActivities()
    setActivities([
  {
    id: "1",
    agentId: "2",
    agentName: "John Agent",
    clientId: "C001",
    action: "Create" as const,
    attribute: "Client Profile",
    beforeValue: "",
    afterValue: "Alice Johnson",
    dateTime: new Date(Date.now() - 1000 * 60 * 30).toISOString(),
  },
  {
    id: "2",
    agentId: "2",
    agentName: "John Agent",
    clientId: "C001",
    action: "Update" as const,
    attribute: "Address",
    beforeValue: "123 Old St",
    afterValue: "123 Orchard Road",
    dateTime: new Date(Date.now() - 1000 * 60 * 60).toISOString(),
  },
  {
    id: "3",
    agentId: "2",
    agentName: "John Agent",
    clientId: "C001",
    action: "Create" as const,
    attribute: "Account",
    beforeValue: "",
    afterValue: "Savings Account",
    dateTime: new Date(Date.now() - 1000 * 60 * 120).toISOString(),
  },
  {
    id: "4",
    agentId: "2",
    agentName: "John Agent",
    clientId: "C001",
    action: "Read" as const,
    attribute: "Client Profile",
    beforeValue: "",
    afterValue: "",
    dateTime: new Date(Date.now() - 1000 * 60 * 180).toISOString(),
  },
]) // Placeholder until API is ready
    setLoading(false)
  }, [])

  const fetchActivities = async () => {
    try {
      const user = getUser()
      const response = await fetch(`/api/activities?agentId=${user?.id}`)
      const data = await response.json()
      setActivities(data)
    } catch (error) {
      console.error("Failed to fetch activities:", error)
    } finally {
      setLoading(false)
    }
  }

  const filteredActivities = activities.filter((a) => {
    if (filter === "all") return true
    return a.action.toLowerCase() === filter
  })

  const getActionColor = (action: string) => {
    switch (action) {
      case "Create":
        return "bg-green-500/10 text-green-700 dark:text-green-400"
      case "Update":
        return "bg-blue-500/10 text-blue-700 dark:text-blue-400"
      case "Delete":
        return "bg-red-500/10 text-red-700 dark:text-red-400"
      case "Read":
        return "bg-gray-500/10 text-gray-700 dark:text-gray-400"
      default:
        return "bg-gray-500/10 text-gray-700 dark:text-gray-400"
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
                <h1 className="text-3xl font-bold">My Activity Log</h1>
                <p className="text-muted-foreground">Track all your actions and changes</p>
              </div>
              <Select value={filter} onValueChange={setFilter}>
                <SelectTrigger className="w-[180px]">
                  <SelectValue />
                </SelectTrigger>
                <SelectContent>
                  <SelectItem value="all">All Actions</SelectItem>
                  <SelectItem value="create">Create Only</SelectItem>
                  <SelectItem value="update">Update Only</SelectItem>
                  <SelectItem value="delete">Delete Only</SelectItem>
                  <SelectItem value="read">Read Only</SelectItem>
                </SelectContent>
              </Select>
            </div>

            <Card>
              <CardHeader>
                <CardTitle className="flex items-center gap-2">
                  <Activity className="h-5 w-5" />
                  Activity History
                </CardTitle>
                <CardDescription>All your actions in the CRM system</CardDescription>
              </CardHeader>
              <CardContent>
                <ScrollArea className="h-[600px] pr-4">
                  {loading ? (
                    <div className="text-center text-muted-foreground py-8">Loading activities...</div>
                  ) : filteredActivities.length === 0 ? (
                    <div className="text-center text-muted-foreground py-8">No activities found</div>
                  ) : (
                    <div className="space-y-4">
                      {filteredActivities.map((activity) => (
                        <div key={activity.id} className="flex items-start gap-4 pb-4 border-b last:border-0">
                          <Badge className={getActionColor(activity.action)}>{activity.action}</Badge>
                          <div className="flex-1 space-y-1">
                            <p className="text-sm font-medium">
                              {activity.action === "Create" && `Created ${activity.attribute}`}
                              {activity.action === "Update" && `Updated ${activity.attribute}`}
                              {activity.action === "Delete" && `Deleted ${activity.attribute}`}
                              {activity.action === "Read" && `Viewed ${activity.attribute}`}
                            </p>
                            <p className="text-xs text-muted-foreground">Client ID: {activity.clientId}</p>
                            {activity.action === "Update" && activity.beforeValue && activity.afterValue && (
                              <p className="text-xs text-muted-foreground">
                                Changed from "{activity.beforeValue}" to "{activity.afterValue}"
                              </p>
                            )}
                            {activity.action === "Create" && activity.afterValue && (
                              <p className="text-xs text-muted-foreground">Value: {activity.afterValue}</p>
                            )}
                            <p className="text-xs text-muted-foreground">
                              {formatDistanceToNow(new Date(activity.dateTime), { addSuffix: true })}
                            </p>
                          </div>
                        </div>
                      ))}
                    </div>
                  )}
                </ScrollArea>
              </CardContent>
            </Card>
          </div>
        </main>
        </div>
      </div>
    </RoleGuard>
  )
}
