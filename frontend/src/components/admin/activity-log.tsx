"use client"

import { useEffect, useState } from "react"
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card"
import { Badge } from "@/components/ui/badge"
import { ScrollArea } from "@/components/ui/scroll-area"
import { formatDistanceToNow } from "date-fns"
import { apiClient } from "@/lib/api-client"

interface Activity {
  id: string
  agentId: string
  agentName: string
  clientId: string
  action: "Create" | "Read" | "Update" | "Delete"
  attribute: string
  dateTime: string
}

export function ActivityLog() {
  const [activities, setActivities] = useState<Activity[]>([])
  const [loading, setLoading] = useState(true)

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
    dateTime: new Date(Date.now() - 1000 * 60 * 30).toISOString(),
  },
  {
    id: "2",
    agentId: "2",
    agentName: "John Agent",
    clientId: "C001",
    action: "Update" as const,
    attribute: "Address",
    dateTime: new Date(Date.now() - 1000 * 60 * 60).toISOString(),
  },
  {
    id: "3",
    agentId: "3",
    agentName: "Jane Smith",
    clientId: "C002",
    action: "Create" as const,
    attribute: "Account",
    dateTime: new Date(Date.now() - 1000 * 60 * 120).toISOString(),
  },
])
  setLoading(false)
  }, [])

  const fetchActivities = async () => {
    try {
      const response = await apiClient.get<Activity[]>("/api/admin/activities")
      if (response.data) {
        setActivities(response.data)
      }
    } catch (error) {
      console.error("Failed to fetch activities:", error)
    } finally {
      setLoading(false)
    }
  }

  const getActionColor = (action: string) => {
    switch (action) {
      case "Create":
        return "bg-green-500/10 text-green-700 dark:text-green-400"
      case "Update":
        return "bg-blue-500/10 text-blue-700 dark:text-blue-400"
      case "Delete":
        return "bg-red-500/10 text-red-700 dark:text-red-400"
      default:
        return "bg-gray-500/10 text-gray-700 dark:text-gray-400"
    }
  }

  return (
    <Card>
      <CardHeader>
        <CardTitle>Recent Activity</CardTitle>
        <CardDescription>All agent activities across the system</CardDescription>
      </CardHeader>
      <CardContent>
        <ScrollArea className="h-[400px] pr-4">
          {loading ? (
            <div className="text-center text-muted-foreground py-8">Loading activities...</div>
          ) : activities.length === 0 ? (
            <div className="text-center text-muted-foreground py-8">No activities yet</div>
          ) : (
            <div className="space-y-4">
              {activities.map((activity) => (
                <div key={activity.id} className="flex items-start gap-4 pb-4 border-b last:border-0">
                  <Badge className={getActionColor(activity.action)}>{activity.action}</Badge>
                  <div className="flex-1 space-y-1">
                    <p className="text-sm font-medium">
                      {activity.agentName} {activity.action.toLowerCase()}d {activity.attribute}
                    </p>
                    <p className="text-xs text-muted-foreground">Client ID: {activity.clientId}</p>
                  </div>
                  <p className="text-xs text-muted-foreground">
                    {formatDistanceToNow(new Date(activity.dateTime), { addSuffix: true })}
                  </p>
                </div>
              ))}
            </div>
          )}
        </ScrollArea>
      </CardContent>
    </Card>
  )
}
